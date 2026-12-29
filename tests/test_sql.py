"""Load a few awkward made-up orders into a spare database and check the reporting table.

Needs TEST_DATABASE_URL. The tables in that database are replaced, so never point it at real data.
"""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import db  # noqa: E402
import load  # noqa: E402

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")

FILES = {
    "customers": "id,person,zip,city,state\nc1,p1,01000,sao paulo,SP\nc2,p1,20000,rio,RJ\nc3,p2,99999,nowhere,RJ\nc4,p3,01000,sao paulo,SP\n",
    "sellers": "id,zip,city,state\ns1,01000,sao paulo,SP\ns2,20000,rio,RJ\n",
    "products": "id,cat,a,b,c,w,l,h,x\np1,brinquedos,1,1,1,500,1,1,1\np2,,1,1,1,300,1,1,1\n",
    "category_translation": "\ufeffpt,en\nbrinquedos,toys\n",
    "orders": "id,customer,status,bought,approved,carrier,delivered,promised\n"
              # arrives in the evening of the promised day: on time
              "o1,c1,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-03 10:00:00,2018-01-10 20:00:00,2018-01-10 00:00:00\n"
              # one day after the promise, and the seller missed the deadline
              "o2,c2,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-08 10:00:00,2018-01-11 00:30:00,2018-01-10 00:00:00\n"
              # postcode with no known location
              "o3,c3,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-03 10:00:00,2018-01-05 10:00:00,2018-01-10 00:00:00\n"
              # cancelled, with no items at all
              "o4,c4,canceled,2018-01-01 10:00:00,,,,2018-01-10 00:00:00\n",
    "order_items": "order,no,product,seller,limit,price,freight\n"
                   "o1,1,p2,s1,2018-01-05 00:00:00,10.00,1.00\n"
                   "o1,2,p1,s2,2018-01-05 00:00:00,30.00,2.00\n"
                   "o2,1,p1,s1,2018-01-05 00:00:00,20.00,3.00\n"
                   "o3,1,p2,s1,2018-01-05 00:00:00,5.00,1.00\n",
    "order_payments": "order,no,type,inst,amount\no1,1,voucher,1,13.00\no1,2,credit_card,1,30.00\no2,1,boleto,1,23.00\no3,1,boleto,1,6.00\n",
    "order_reviews": "id,order,score,title,message,created,answered\n"
                     "r1,o1,1,,\"wrong,\nitem\",2018-01-11 00:00:00,2018-01-12 00:00:00\n"
                     "r2,o1,5,,,2018-01-13 00:00:00,2018-01-14 00:00:00\n",
    # the third point is in Portugal and must be ignored
    "geolocation": "zip,lat,lng,city,state\n01000,-23.55,-46.63,sao paulo,SP\n20000,-22.91,-43.17,rio,RJ\n20000,38.70,-9.10,rio,RJ\n",
}


@pytest.fixture(scope="module")
def orders(tmp_path_factory):
    folder = tmp_path_factory.mktemp("raw")
    for table, name in load.FILES:
        (folder / name).write_text(FILES[table], encoding="utf-8")
    old, db.DATABASE_URL = db.DATABASE_URL, URL
    try:
        load.load(folder)
        load.check()
        with db.connect() as conn:
            cursor = conn.execute("SELECT * FROM mart.fact_orders")
            names = [c.name for c in cursor.description]
            yield {row[0]: dict(zip(names, row)) for row in cursor}
    finally:
        db.DATABASE_URL = old


def test_arriving_on_the_promised_day_is_on_time(orders):
    assert orders["o1"]["is_late"] is False and orders["o2"]["is_late"] is True


def test_two_items_and_two_payments_do_not_double_the_money(orders):
    assert orders["o1"]["goods_value"] == 40 and orders["o1"]["paid_value"] == 43


def test_the_most_expensive_item_names_the_seller(orders):
    assert orders["o1"]["seller_id"] == "s2" and orders["o1"]["category"] == "toys"
    assert orders["o3"]["category"] == "unknown"


def test_the_latest_review_counts(orders):
    assert orders["o1"]["review_score"] == 5


def test_seller_deadline(orders):
    assert orders["o1"]["seller_shipped_late"] is False and orders["o2"]["seller_shipped_late"] is True


def test_unknown_location_gives_no_distance(orders):
    assert orders["o3"]["distance_km"] is None
    assert 350 < orders["o2"]["distance_km"] < 370          # Rio to São Paulo is about 360 km


def test_cancelled_order_is_kept_but_not_delivered(orders):
    assert orders["o4"]["is_delivered"] is False and orders["o4"]["items"] is None
