# Why do orders arrive late?

Olist is an online marketplace in Brazil. Of 96,470 delivered orders between 2016 and 2018, 6,534 arrived after the day the customer was promised. This project finds out where the time was lost, what it did to reviews, and whether a late order can be spotted early.

**[Open the dashboard](https://sanskarrrrr30.github.io/olist-delivery-delays/)** or [download the Power BI report](https://github.com/Sanskarrrrr30/olist-delivery-delays/raw/main/powerbi/late-deliveries.pbix)

![Late rate by month and by state](images/when-and-where.png)

## What I found

1. **The carrier loses more time than the seller.** In 72% of late orders the seller had shipped before its deadline. Late parcels spent 28 days with the carrier on average; the rest took 8.
2. **Three months hold almost half the problem.** Orders placed in November 2017, February 2018 and March 2018 make up 48% of all late orders. In March, 19% were late.
3. **Rio de Janeiro stands out.** It gets 13% of orders and 23% of the late ones. São Paulo, next door, has a late rate of 4.5% against Rio's 12.1%.
4. **Late orders get bad reviews.** 54% of reviews for late orders gave one star, against 7% for the rest. The jump starts with the first few days: 25% at 1 to 3 days late, 59% at 4 to 7.
5. **Late shipping is concentrated.** 50 of 2,959 sellers (1.7%) account for 40% of shipments that missed the seller's own deadline.
6. **Most promises are very cautious.** The typical order is promised in 24 days and arrives in 10.

![Days spent with the seller and with the carrier](images/who-loses-the-time.png)

## What I would do about it

- Take the Rio route and the February to March 2018 delays to the carriers first. That is where most late orders are.
- Review the 50 sellers with the most late shipments. That is a small enough list to handle by hand.
- Message customers when a parcel looks risky, before the promised day passes.

## Spotting late orders early

When the carrier takes a parcel, a logistic regression scores its risk. It uses the days left until the promise, the distance, recent delivery times in that state, and the seller's record.

I tested it the way it would be used: for each month, train on what was known before the month began, then predict that month. I picked the model on October 2017 to February 2018, then scored March to August 2018 once.

If staff can check one order in ten:

| How the orders are picked | Of the checked orders, really late | Of all late orders, caught |
|---|---|---|
| At random | 7.5% | 10% |
| Fewest days left until the promise | 16.0% | 21.3% |
| Fewest spare days (days left minus the usual carrier time) | 23.9% | 31.9% |
| **Logistic regression** | **26.7%** | **35.7%** |
| Gradient boosted trees | 27.2% | 36.4% |

The simple "spare days" rule gets most of the way there, and the model adds a little on top. The boosted trees came out slightly ahead on the final months. I kept logistic regression because it won on the months used for choosing, and switching afterwards would mean picking a winner by looking at the answers.

About three in four alerts are false alarms, so this suits a cheap action like a message, not a refund. An earlier version that predicted at the moment of purchase was barely better than ranking by state, so I moved the prediction to carrier handover.

## Power BI report

The same analysis as a three-page Power BI report. The state filter applies to all pages.

![Late rate by month and state in Power BI](images/powerbi-when-and-where.jpg)
![Days with the seller and the carrier, and the sellers with most late shipments](images/powerbi-who-loses-the-time.jpg)
![One-star reviews by arrival day, and the late-order model against simple rules](images/powerbi-what-it-costs.jpg)

To look at it, open [`late-deliveries.pbix`](powerbi/late-deliveries.pbix) in Power BI Desktop (free, Windows). The data is inside the file.

The model has one row per order, linked to a date table and a state table. All figures are DAX measures. The totals match the SQL results: 96,203 orders placed from January 2017, of which 6,531 were late. The report leaves out the few hundred orders from 2016.

`late-deliveries.pbip` is the same report saved as text files, so changes show up in Git. To load the data yourself, run `python src/export_powerbi.py`, open the `.pbip`, set the `DataFolder` parameter to your `data\powerbi\` folder under Transform data, and refresh.

## How it works

```
Kaggle CSVs -> PostgreSQL raw tables -> mart.fact_orders (one row per order) -> SQL answers
                                                                             -> model
                                                                             -> dashboard (docs/)
                                                                             -> Power BI report (powerbi/)
```

| Folder | What is in it |
|---|---|
| `sql/` | Tables, the one-row-per-order model, data checks, and the six questions in `sql/analysis/` |
| `src/` | Download, load, model inputs, training, dashboard and Power BI exports |
| `docs/` | The dashboard: plain HTML, CSS and JavaScript, no libraries |
| `powerbi/` | The Power BI report as one file (`.pbix`) and as text files (`.pbip`) |
| `tests/` | Awkward made-up orders loaded into a real PostgreSQL, and a check that the model never sees the future |

Choices that change the numbers:

- **Late** means delivered after the promised day. Arriving that evening is on time. Comparing exact timestamps instead would report 8.1% late, because every promise is stored as midnight.
- **One row per order.** Orders can have several items and several payments. Joining both directly would count money twice, so each is added up first.
- **Seller and category** of an order come from its most expensive item. Only the latest review counts.

## Run it yourself

You need Python 3.13 and PostgreSQL 14 or newer.

```
git clone https://github.com/Sanskarrrrr30/olist-delivery-delays.git
cd olist-delivery-delays
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
createdb -U postgres olist
```

Tell the scripts where the database is. Use your own password.

```
set DATABASE_URL=postgresql://postgres:PASSWORD@127.0.0.1:5432/olist
```

In PowerShell that is `$env:DATABASE_URL = "..."`, and on macOS or Linux `export DATABASE_URL=...`. Then:

```
python src/get_data.py              # 45 MB from Kaggle, no account needed
python src/load.py                  # builds the tables and stops if a check fails
python src/train.py --final         # tests the model
python src/export_dashboard.py      # writes docs/data.json
python -m http.server -d docs       # dashboard at http://localhost:8000
```

`pytest` runs the tests. The database tests need a second, empty database in `TEST_DATABASE_URL`, because they replace its tables.

## Limits

- Only delivered orders are studied. About 3% never arrived or were cancelled, and those customers are not counted as late.
- The data doesn't name the carrier, so "the carrier" may be several companies.
- Late orders and bad reviews go together, but this is not an experiment. Other problems with an order could push the score down too.
- The data ends in 2018. The method carries over; the figures may not.

## Data and licence

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. The raw files are not in this repo. `docs/data.json` holds totals made from them, and `powerbi/late-deliveries.pbix` holds a reduced table of orders. Both keep the same licence. The code is under the MIT licence. The Barlow font is under the SIL Open Font License.
