# 🌙 Zippto Night Owl — Business Intelligence Dashboard

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-purple)
![Plotly](https://img.shields.io/badge/Plotly-Visualization-blue)

---

# 📌 Project Overview

**Are late-night orders making or losing money?**

Zippto Night Owl is an end-to-end Business Intelligence and Data Analytics project developed using **Python, Pandas, SQL, Plotly, and Streamlit**.

The project analyzes late-night grocery delivery operations between 12 AM and 4 AM to understand business profitability, customer behaviour, delivery performance, and operational costs.

The dashboard helps business teams make data-driven decisions about late-night delivery services.

---

# 🚀 Dashboard Features

## 📊 Business Overview

- Total Delivered Orders
- Total GMV
- Average Order Value (AOV)
- Contribution Margin per Order
- On-time Delivery Percentage
- Interactive Dashboard Filters

## 🌙 Day vs Night Analysis

- Day vs Night Order Comparison
- Night Order Share
- Average Order Value Comparison
- Contribution Margin Analysis
- Refund Rate Comparison
- Delivery Performance

## 🏙 City-wise Performance

- GMV by City
- Contribution Margin by City
- Most Profitable City
- Lowest Performing City
- City-wise Night Order Analysis

## 📈 Weekly and Hourly Trends

- Weekly Order Trends
- Day vs Night Order Patterns
- Hourly Demand Analysis
- Interactive Trend Charts

## 🤖 AI-style Business Insights

- Automatic business insight summaries
- Identify high and low profitability areas
- Highlight unusual business trends
- Rule-based recommendations

## 🔮 Forecast Explorer

- Historical Weekly Order Trends
- Four-week Trend Estimate
- Interactive Forecast Visualization

*Note: The current forecast is a simple trend-based estimate, not an XGBoost or trained machine learning model.*

## 🌓 Dashboard Experience

- Dark Mode
- Light Mode
- Interactive Charts
- Chart Explanation Pages
- Animated Dashboard Header
- Dynamic Filters

---

# 🖼 Dashboard Screenshots

## Home Page

![Home Page](images/image.png)

# 📂 Dataset

The project uses the provided Zippto business dataset.

### Dataset Files

- `orders.csv`
- `customers.csv`
- `stores.csv`
- `riders.csv`
- `experiment_assignment.csv`
- `cost_rider_by_hour.csv`
- `cost_sheet.json`

### Data Cleaning

- Duplicate order removal
- City name standardization
- UTC to IST timestamp conversion
- Test order removal
- Refund handling
- Delivered order filtering

---

# 📊 Key Business Questions

1. How many delivered orders remain after data cleaning?
2. Which city generates the highest net GMV?
3. What percentage of orders happen at night?
4. How does Night AOV compare with Day AOV?
5. Which period has better on-time delivery?
6. Is Night contribution margin positive or negative?
7. Which city has the lowest Night profitability?
8. What is the Night customer repeat rate?
9. How do refund rates compare between Day and Night?
10. How many duplicate records were removed?
11. How many timestamps were originally in UTC?
12. Does free delivery increase Night orders?

---

# 🧹 Project Workflow

```text
Raw Business Data
       |
       ▼
Data Cleaning
       |
       ▼
Data Validation
       |
       ▼
Exploratory Data Analysis
       |
       ▼
SQL Business Analysis
       |
       ▼
Unit Economics Analysis
       |
       ▼
Experiment Analysis
       |
       ▼
Business Insights
       |
       ▼
Streamlit Dashboard
       |
       ▼
CFO Recommendations
```

---

# 💻 Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data Analysis |
| Pandas | Data Cleaning |
| NumPy | Numerical Calculations |
| SQL | Business Queries |
| Plotly | Interactive Visualizations |
| Streamlit | Dashboard Development |
| GitHub | Version Control |
| Streamlit Cloud | Dashboard Deployment |

---

# 📂 Project Structure

```text
Zippto-Night-Owl/
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── cleaned/
│       └── orders_since_launch_dashboard.csv
│
├── sql/
│   ├── data_cleaning.sql
│   └── business_questions.sql
│
├── report/
│   └── final_report.md
│
├── screenshots/
│   ├── 01_overview.png
│   ├── 02_profit_analysis.png
│   ├── 03_city_analysis.png
│   ├── 04_time_analysis.png
│   └── 05_forecast.png
│
├── run_analysis.py
├── requirements.txt
├── README.md
└── .gitignore
```

---

# ⚙️ Installation

### Clone Repository

```bash
git clone https://github.com/Vaishnavilabhasetwar/Zippto-Night-Owl.git
```

### Go to Project Folder

```bash
cd Zippto-Night-Owl
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Install Packages

```bash
pip install -r requirements.txt
```

### Run Analysis

```bash
python run_analysis.py
```

### Run Dashboard

```bash
python -m streamlit run dashboard/app.py
```

---

# 🌐 Live Dashboard

**Streamlit Cloud:**

[Add your deployed Streamlit dashboard URL here]

---

# 🎯 Business Value

This project helps businesses:

- Understand late-night delivery profitability.
- Identify profitable and loss-making cities.
- Analyze customer repeat behaviour.
- Improve delivery operations.
- Monitor refunds and discounts.
- Evaluate free-delivery experiments.
- Make data-driven business decisions.

---

# 🔮 Future Improvements

- Advanced Machine Learning Forecasting
- Real-time Data Integration
- Advanced Experiment Statistical Analysis
- Automated Business Recommendations
- Database Integration
- Interactive AI-powered Data Assistant

---

# 👩‍💻 Author

**Vaishnavi Labhasetwar**

Artificial Intelligence and Data Science Engineering Student | Data Analytics Enthusiast



---

**Zippto Night Owl — Turning Late-Night Orders into Business Insights.** 🌙