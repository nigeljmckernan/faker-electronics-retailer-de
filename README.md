# Faker Electronics Retailer - Data Engineering Project
Nigel McKernan

- [Data Pipeline](#data-pipeline)
- [Data Generation Process](#data-generation-process)
- [Technologies Used](#technologies-used)
- [Pipeline Diagram](#pipeline-diagram)
- [How To Run](#how-to-run)
- [AI Usage Disclosure](#ai-usage-disclosure)
- [Closing Notes](#closing-notes)
  - [On Synthetic Data Generation](#on-synthetic-data-generation)
  - [On Using Cosmos vs Airflow](#on-using-cosmos-vs-airflow)

This project demonstrates a complete data engineering pipeline for a
fictional electronics retailer in Canada.

Its purpose is to contribute to my portfolio and showcase my data
engineering skills. Especially in a domain that I am professionally
familiar with; retail and CPG in Canada.

This fictional retailer is e-commerce-only for now, as there are no
“stores” in the generated source and modeled data, however if I revise
the data generation process in the future to include store data, this
pipeline should be able to accommodate it.

# Data Pipeline

In broad strokes, the pipeline consists of the following stages:

- Data Generation
  - Using a combination of `faker`, `numpy`, `random`, and `pandas`
    Python libraries, synthetic data about products, customers are
    generated. Transaction history is then generated based on that
    information.
  - The data generation process I detail further in a [separate
    section](#data-generation-process).
- Ingestion to Snowflake
  - This generated data is ingested into a source database on Snowflake
    using a combination of Python Stored Procedures and Python local
    UDF’s.
  - I wrote both Python Stored Procedures and Python local UDF’s to
    showcase that I can write both, depending on the use case. However,
    certain operations are more expensive in terms of time to complete,
    primarily the order generation process.
    - For a portfolio project like this, I elected to use a *local*
      Python UDF so my costs on Snowflake wouldn’t balloon excessively.
- Modeling in Snowflake
  - `dbt` is used to model the transformations into staging and marts
    layers, across different `DEV` and `PRD` databases.
  - Models in the `staging` layer are mostly data type coercions and
    minor cleanup of the source data, instantiated into non-materialized
    `VIEW`s.
  - Models in the `marts` layer are supposed to be business-facing
    `TABLE`s, used for hypothetical downstream reporting, ad-hoc
    analyses, etc.
  - There are some mock ad-hoc reports in the `analyses` folder to
    demonstrate how these models might be used by a hypothetical Data
    Analyst or similar roles.
  - I included two `snapshots`, however I elected to manually write
    `SCD-2` queries for certain slowly-changing dimensions
    (e.g. `dim_customer_history`) to showcase my ability to write such
    queries.
    - Also, `dbt snapshot`s only captured changes relative to when the
      snapshot was first created, not the full history of changes over
      time.
- Orchestration
  - Unlike my other [Data Engineering
    project](https://github.com/nigeljmckernan/van_311_requests_de), I
    elected to use Astronomer Cosmos, as it has much better native
    handling of `dbt` projects than standard Airflow.
    - `dbt` dependency installation, tasks, testing, and handling
      provider connections (i.e. Snowflake) are all handled
      out-of-the-box with Cosmos, unlike a standard Airflow DAG.

# Data Generation Process

The data generation process is designed to create synthetic data that
mimics an e-commerce electronics retailer in Canada.

As to the degree of realism achieved, I believe that the sales data
itself was semi-realistic; based off my previous experience in a fashion
omni-channel retailer; transaction basket amounts tend to follow some
sort of Gamma distribution, which I attempted to emulate by having first
having the units sold of the product follow a Gamma distribution, where
the disribution’s scale was endogenously determined by the product’s
price.

Store sales usually follow some sort of standard Gamma distribution.

Online sales tend to differ slightly, usually due to the implementation
of Free Shipping Thresholds; the threshold basically creates a two
different Gamma disributions, below and above the threshold, that are
somewhat blended together.

I decided that trying to simulate this would be too much, so I elected
to just use a simple Gamma distribution for all sales.

Broadly, the units sold follow the following distribution:

$$\text{Units Sold} \sim \text{Gamma}(2, 30 / \sqrt{\text{Price}})$$

where the shape parameter is fixed at 2, and the scale parameter is
inversely proportional to the square root of the product’s price, in
keeping with the Law of Demand.

Other parts of the Data Generation Process I would say do not adhere to
a high degree of realism across many aspects:

- Vendor prices and stock/inventory levels are modeled.
  - Any any subsequent sell-through and promotions are not modeled.
- Promotions, markdowns, and other variable pricing are not captured in
  the Sales data generated
  - As well as other effects: seasonality, weather, etc.
- Every customer has an equal random probability of purchasing any
  product or making a transaction.
  - Realistically, tranches of customers tend to fit into differing
    sizes of spending habit buckets, which wasn’t capture here.
- Exogenous shocks in the broader economy, or supply chain/vendor shocks
  are not captured.
- Common combinations of products appearing in transactions are not
  captured.
  - An item’s probability of appearing in a transaction is *independent*
    of other items’ probabilities, which is not very realistic.

I may revisit this project in the future to improve the realism of the
data generation process, but for now, the adherence to realism of the
generated data is not the goal of the project; the goal is to have a
semi-realistic dataset to practice data engineering skills on.

# Technologies Used

- Python
- dbt
- Airflow (via Astronomer Cosmos)
- faker
- Snowflake
  - Stored Procedures
  - Views
  - Tables
  - Stages

# Pipeline Diagram

![](images/faker_elec_diagram.jpg)

# How To Run

Most of what’s needed to run is encapsulated inside the Airflow
(i.e. Cosmos) Docker container.

1.  `git clone` and `cd` into this repo.
2.  Create a virtual environment of your preference (I used `venv`), and
    install the all the requirements via
    `pip install -r requirements.txt`
3.  Run `astro dev start` to start the Airflow container.

# AI Usage Disclosure

Since the goal of this protfolio project is *not* on the quality of
synthetically-generated data, I opted to lean on LLM’s to generate the
code to generate the synthetic data to expedite that part of the
process, as that was not the focus of the project.

Despite that, I still had to heavily adapt or change parts of the code
generated to fit my needs for this project, especially for adapting the
code to be run as Snowflake Stored Procedures. I additionally wrote all
the docstrings and added all the type hints.

Outside of that, *all* the SQL queries in the `staging`, `marts`, and
`analyses` layers, the `snapshots` (unused), two of the macros, and the
models/sources documentation (including the generic tests) in
`sources.yml` and `schema.yml` were all hand-written by me.

# Closing Notes

## On Synthetic Data Generation

Before I started this project, I hypothesized that based off my previous
experience in the retail space and my familiarity with how that
data-generation process looks, I could save a lot of time by getting an
LLM to generate the needed code to generate synthetic data per the
prompts I wrote.

However, the generated syntehtic data does not adhere to a close-enough
degree of realism (at least in this initial commit), so trying to use
this modeled data in downstream tasks (i.e. data analysis, machine
learning) seems like a moot point, as the results would be meaningless
or indecipherable.

Finally, I spent a significant amount of time adapting the code
generated by the LLM that cut into time I could have spent on other
aspects of the project, or on other projects. I’m not sure whether
manually writing the code would have been faster or slower than using an
LLM, but the unanticpated challenges have made me question using
generated synthetic data in a personal/portfolio project again due to
the high opportunity cost.

## On Using Cosmos vs Airflow

With regards to the more Data Engineering-focused aspects, using Cosmos
was a huge boon for me, as compared to my previous Data Engineering
potfolio project using standard out-of-the-box Airflow, Cosmos made it
much easier to manage the DAGs and their dependencies, and the testing
therein.

That being said, at the time of writing, there is conflicting
information on how to successfully set up and use Cosmos, even within
Astronomer’s own documentation, which made it difficult to know the
“right” way to do it.

For example, per Astronomer’s own documentation, it *explicitly*
mentions that you have to set several environment variables that the
container use, including the `AIRFLOW_HOME` variable. You *do not need*
to set these variables, as they are already set in the base image used.

Additionally, the standard recommended approach for setting up Airflow
uses Docker Compose for most of the configuration of the container,
whilst Cosmos does not use Compose. Additionally, the image that Cosmos
uses is configured to do a lot of operations that I was assuming I
needed to do, but were already taken care of (i.e. bind mounts,
`MOVE`/`COPY` operations within the `Dockerfile`), without that being
mentioned in a lot of the documentation I found online.
