from fastapi import FastAPI, UploadFile, File
import pandas as pd
import plotly.express as px
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import io

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

html_template = """
<!DOCTYPE html>
<html>
<head>
    <title>CSV/Excel Data Dashboard</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <h1>CSV / Excel Data Dashboard</h1>
    <div class="upload-box">
        <form action="/upload-file/" enctype="multipart/form-data" method="post">
            <label for="file">Upload your CSV or Excel file:</label><br>
            <input type="file" id="file" name="file" accept=".csv, .xls, .xlsx" required><br>
            <button type="submit">Upload & Analyze</button>
        </form>
    </div>
    {content}
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(html_template.format(content=""))


@app.post("/upload-file/", response_class=HTMLResponse)
async def upload_file(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        filename = file.filename.lower()

        # Read CSV or Excel
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        elif filename.endswith((".xls", ".xlsx")):
            df = pd.read_excel(io.BytesIO(contents))
        else:
            return HTMLResponse(
                html_template.format(
                    content="<p style='color:red;'>Error: Only CSV or Excel files are allowed.</p>"
                )
            )

        # Ensure required columns exist
        required_cols = {"Date", "Product", "Sales"}
        if not required_cols.issubset(df.columns):
            return HTMLResponse(
                html_template.format(
                    content="<p style='color:red;'>Error: File must contain columns: Date, Product, Sales</p>"
                )
            )

        # Convert Date
        df["Date"] = pd.to_datetime(df["Date"])

        # Summary metrics
        total_sales = df["Sales"].sum()
        top_product = df.groupby("Product")["Sales"].sum().idxmax()
        avg_sales_per_product = df.groupby("Product")["Sales"].mean()

        # Chart 1: Monthly Sales Trend
        monthly_sales = (
            df.groupby(df["Date"].dt.to_period("M"))["Sales"].sum().reset_index()
        )
        monthly_sales["Date"] = monthly_sales["Date"].astype(str)
        fig1 = px.line(monthly_sales, x="Date", y="Sales", title="Monthly Sales Trend")
        chart1_html = fig1.to_html(full_html=False)

        # Chart 2: Sales by Product (Bar)
        product_sales = df.groupby("Product")["Sales"].sum().reset_index()
        fig2 = px.bar(
            product_sales,
            x="Product",
            y="Sales",
            title="Total Sales by Product",
            color="Sales",
        )
        chart2_html = fig2.to_html(full_html=False)

        # Chart 3: Product Contribution (Pie)
        fig3 = px.pie(
            product_sales, names="Product", values="Sales", title="Product Contribution"
        )
        chart3_html = fig3.to_html(full_html=False)

        # Chart 4: Average Sales per Product (Optional)
        avg_sales_df = avg_sales_per_product.reset_index()
        avg_sales_df.columns = ["Product", "Avg_Sales"]
        fig4 = px.bar(
            avg_sales_df,
            x="Product",
            y="Avg_Sales",
            title="Average Sales per Product",
            color="Avg_Sales",
        )
        chart4_html = fig4.to_html(full_html=False)

        result_html = f"""
        <div class="result-box">
            <h2>Summary</h2>
            <p><b>Total Sales:</b> {total_sales}</p>
            <p><b>Top Product:</b> {top_product}</p>
            <h2>Charts</h2>
            {chart1_html}
            {chart2_html}
            {chart3_html}
            {chart4_html}
        </div>
        """

        return HTMLResponse(html_template.format(content=result_html))

    except Exception as e:
        return HTMLResponse(
            html_template.format(content=f"<p style='color:red;'>Error: {e}</p>")
        )
