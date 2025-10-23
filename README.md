# 🧾 Sales Insights Dashboard — Sample Project

An interactive **Sales Insights Dashboard** built using **Streamlit**, **Pandas**, **Matplotlib**, and **Prophet** for forecasting.  
This dashboard helps visualize and analyze sales performance, trends, return rates, and seller performance through an intuitive UI.

---

## 🚀 Features

✅ **Interactive Filters** — Filter by date range, category, or seller.  
📈 **Weekly GMV Trends** — View sales performance over time.  
🔮 **Forecasting (Prophet)** — Predict GMV for the next 4 weeks.  
📊 **Top Products** — Explore top-performing SKUs by GMV.  
📉 **Return Analysis** — Identify high-return categories and sellers.  
🧠 **Key Insights Summary** — Automatically generated business insights.  
💾 **Download Filtered Data** — Export filtered results as CSV.

---

## 🗂️ Project Structure


📁 sales-insight-dashboard/
│
├── 📂 data/
│   ├── orders_processed.csv
│   ├── top_skus.csv
│   ├── weekly_gmv.csv
│   └── seller_perf.csv
│
├── dashboard.py
├── requirements.txt
├── .gitignore
└── README.md

````

---

## ⚙️ Installation Guide

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/your-username/sales-insight-dashboard.git
cd sales-insight-dashboard
````

### 2️⃣ Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate      # For macOS/Linux
venv\Scripts\activate         # For Windows
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Run the Dashboard

```bash
streamlit run dashboard.py
```

---

## 📈 Forecasting Section

The dashboard includes an automated **GMV Forecasting Module** powered by **Facebook Prophet**:

* Trains on historical weekly GMV data.
* Predicts the next 4 weeks of GMV.
* Visualizes uncertainty intervals (`yhat_lower`, `yhat_upper`).

---

## 📊 Dashboard Sections Overview

| Section                     | Description                                                 |
| --------------------------- | ----------------------------------------------------------- |
| **High-Level Metrics**      | Displays GMV, total orders, users, and average order value. |
| **Weekly GMV Trend**        | Line chart showing weekly sales performance.                |
| **Forecasting**             | Prophet-based GMV predictions for upcoming weeks.           |
| **Top 20 SKUs**             | Data table of the top SKUs by GMV.                          |
| **Return Rate by Category** | Bar chart highlighting categories with high return rates.   |
| **Seller Performance**      | Scatterplot of GMV vs Return Rate for sellers.              |
| **Returns Deep Dive**       | Additional analysis of return behavior and trends.          |
| **Key Insights**            | Auto-generated summary from data patterns.                  |

---

## 🧮 Example Filters and Exports

You can apply filters interactively:

* **Date Range**: Select from the sidebar.
* **Category / Seller**: Filter specific segments.
* **Download**: Save the filtered data as CSV using

  ```python
  st.download_button(
      label="Download filtered data",
      data=filtered.to_csv(index=False),
      file_name="filtered_orders.csv",
      mime="text/csv"
  )
  ```

---

## 🌐 Deployment (Streamlit Cloud)

To deploy this dashboard online:

1. Push your project to GitHub.
2. Go to [https://share.streamlit.io](https://share.streamlit.io).
3. Connect your GitHub account.
4. Select the repository and the file `dashboard.py`.
5. Click **Deploy** — your public dashboard link will be generated automatically.

Example:

```
https://your-username-sales-insight-dashboard.streamlit.app
```

---

## 🧰 Requirements

Add these dependencies in your `requirements.txt`:

```
streamlit
pandas
matplotlib
seaborn
prophet
```

---

## 🙌 Acknowledgements

* **Streamlit** for interactive visualization.
* **Facebook Prophet** for time series forecasting.
* **Seaborn** & **Matplotlib** for elegant charts.
* **Pandas** for data processing and analytics.

---

## 📄 License

This project is open source under the [MIT License](LICENSE).

---

⭐ If you found this helpful, give it a star on GitHub!
