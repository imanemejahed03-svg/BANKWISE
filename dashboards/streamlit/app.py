
import streamlit as st
import pandas as pd
import joblib
from pathlib import Path

from utils.database import load_table, engine
from sqlalchemy import text

from services.bank_marketing import predict_bank_marketing
from services.paysim import predict_paysim
from services.credit_card import predict_credit_card
from services.model_loader import load_credit_card, load_paysim

# ==================================================
# BANKWISE - APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="BANKWISE",
    page_icon="ðŸ’³",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# GLOBAL THEME - TEMPORARY
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #101A18;
    color: #E8E2D5;
}

[data-testid="stSidebar"] {
    background-color: #172923;
    border-right: 1px solid #294438;
}

[data-testid="stSidebar"] * {
    color: #E8E2D5;
}

h1, h2, h3 {
    color: #D8B56A !important;
}

[data-testid="stMetric"] {
    background: #203A30;
    padding: 22px;
    border-radius: 14px;
    border: 1px solid #405B48;
}

[data-testid="stMetricLabel"] {
    color: #B8C5BA !important;
}

[data-testid="stMetricValue"] {
    color: #D8B56A !important;
}

.stButton > button {
    background-color: #D8B56A;
    color: #101A18;
    border: none;
    border-radius: 9px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #E9CB8B;
    color: #101A18;
}

hr {
    border-color: #405B48;
}

.stCaption {
    color: #A6B5A9;
}

[data-testid="stDataFrame"] {
    border: 1px solid #405B48;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# SIDEBAR - NAVIGATION
# ==================================================

with st.sidebar:

    st.markdown(
        "<h1 style='color:#D8B56A;'>BANKWISE</h1>",
        unsafe_allow_html=True
    )

    st.caption("INTELLIGENT BANKING ANALYTICS")

    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "Overview",
            "Banking Analytics",
            "Machine Learning",
            "Prediction Center",
            "Upload New Data",
            "ETL Automation",
            "Power BI Integration",
            "Monitoring & Testing"
        ],
        key="main_navigation"
    )

    st.divider()

    st.caption("BANKWISE PLATFORM")
    st.success("System Online")
    st.caption("Data Warehouse: PostgreSQL")


# ==================================================
# PAGE 1 - OVERVIEW
# ==================================================

if page == "Overview":

    st.title("Banking Analytics Overview")

    st.caption(
        "Centralized intelligence for banking data, "
        "fraud detection and predictive analytics."
    )

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Datasets", "03")
    col2.metric("Gold Tables", "08")
    col3.metric("Gold Records", "956")
    col4.metric("Data Warehouse", "PostgreSQL")

    st.divider()

    st.subheader("Analytics Modules")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### Bank Marketing")
        st.write("Customer subscription analysis.")

    with col2:
        st.markdown("### Credit Card Fraud")
        st.write("Fraud detection and transaction analysis.")

    with col3:
        st.markdown("### PaySim")
        st.write("Financial transaction analysis.")


# ==================================================
# PAGE 2 - BANKING ANALYTICS
# ==================================================

elif page == "Banking Analytics":

    @st.fragment(run_every="10s")
    def render_banking_analytics():

        st.title("Banking Analytics")

        st.caption(
            "Explore and analyze banking datasets."
        )

        dataset = st.radio(
            "Select Dataset",
            [
                "Bank Marketing",
                "Credit Card Fraud",
                "PaySim"
            ],
            horizontal=True
        )

        st.divider()

        # ==================================================
        # BANK MARKETING
        # ==================================================

        if dataset == "Bank Marketing":

            try:
                monthly = load_table(
                    "bank_marketing", "monthly"
                )

                segments = load_table(
                    "bank_marketing", "segments"
                )

            except Exception as e:
                st.error(f"Database loading error: {e}")
                st.stop()

            st.title("Bank Marketing Analytics")

            st.caption(
                "Campaign Performance & Customer Intelligence"
            )

            st.divider()

            # DATA PROCESSING

            total_contacts = int(
                monthly["total_contacts"].sum()
            )

            total_subscriptions = int(
                monthly["total_subscriptions"].sum()
            )

            conversion_rate = (
                total_subscriptions / total_contacts * 100
                if total_contacts > 0 else 0
            )

            total_segment_contacts = segments[
                "total_contacts"
            ].sum()

            average_duration = (
                (
                    segments["average_call_duration"]
                    * segments["total_contacts"]
                ).sum() / total_segment_contacts
                if total_segment_contacts > 0 else 0
            )

            # KPIs

            st.subheader("Campaign Performance")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Contacts",
                f"{total_contacts:,}"
            )

            col2.metric(
                "Total Subscriptions",
                f"{total_subscriptions:,}"
            )

            col3.metric(
                "Conversion Rate",
                f"{conversion_rate:.2f}%"
            )

            col4.metric(
                "Average Call Duration",
                f"{average_duration:.1f} sec"
            )

            st.divider()

            # MONTHLY PERFORMANCE

            st.subheader("Monthly Performance")

            month_order = [
                "jan", "feb", "mar", "apr",
                "may", "jun", "jul", "aug",
                "sep", "oct", "nov", "dec"
            ]

            monthly["month"] = (
                monthly["month"].astype(str).str.lower()
            )

            monthly["month"] = pd.Categorical(
                monthly["month"],
                categories=month_order,
                ordered=True
            )

            monthly = monthly.sort_values("month")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Contacts vs Subscriptions"
                )

                chart_data = monthly.set_index("month")[
                    [
                        "total_contacts",
                        "total_subscriptions"
                    ]
                ]

                st.bar_chart(
                    chart_data,
                    color=["#D8B56A", "#4DAD85"]
                )

            with col2:

                st.markdown(
                    "#### Monthly Conversion Rate"
                )

                conversion_data = monthly.set_index(
                    "month"
                )[["conversion_rate"]]

                st.line_chart(
                    conversion_data,
                    color="#D8B56A"
                )

            st.divider()

            # CUSTOMER SEGMENTATION

            st.subheader("Customer Segmentation")

            col1, col2, col3 = st.columns(3)

            with col1:

                selected_job = st.selectbox(
                    "Job",
                    ["All"] + sorted(
                        segments["job"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            with col2:

                selected_education = st.selectbox(
                    "Education",
                    ["All"] + sorted(
                        segments["education"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            with col3:

                selected_marital = st.selectbox(
                    "Marital Status",
                    ["All"] + sorted(
                        segments["marital"]
                        .dropna()
                        .unique()
                        .tolist()
                    )
                )

            filtered = segments.copy()

            if selected_job != "All":
                filtered = filtered[
                    filtered["job"] == selected_job
                ]

            if selected_education != "All":
                filtered = filtered[
                    filtered["education"] == selected_education
                ]

            if selected_marital != "All":
                filtered = filtered[
                    filtered["marital"] == selected_marital
                ]

            st.caption(
                f"{len(filtered):,} customer segments matching filters"
            )

            # SEGMENT CHARTS

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Subscriptions by Job"
                )

                job_data = (
                    filtered.groupby("job")[
                        "total_subscriptions"
                    ]
                    .sum()
                    .sort_values(ascending=False)
                )

                st.bar_chart(
                    job_data,
                    color="#D8B56A"
                )

            with col2:

                st.markdown(
                    "#### Subscriptions by Education"
                )

                education_data = (
                    filtered.groupby("education")[
                        "total_subscriptions"
                    ]
                    .sum()
                    .sort_values(ascending=False)
                )

                st.bar_chart(
                    education_data,
                    color="#4DAD85"
                )

            st.divider()

            # SEGMENT DETAILS

            st.subheader("Customer Segment Details")

            display_columns = [
                "job",
                "marital",
                "education",
                "total_contacts",
                "total_subscriptions",
                "average_balance",
                "average_age",
                "conversion_rate"
            ]

            st.dataframe(
                filtered[display_columns],
                use_container_width=True,
                hide_index=True
            )

        # ==================================================
        # CREDIT CARD FRAUD
        # ==================================================

        elif dataset == "Credit Card Fraud":

            st.title("Credit Card Fraud Analytics")

            st.caption(
                "Fraud Detection & Transaction Intelligence"
            )

            try:
                kpis = load_table(
                    "creditcard", "fraud_kpis"
                )

                by_class = load_table(
                    "creditcard", "fraud_by_class"
                )

                hourly = load_table(
                    "creditcard", "fraud_hourly"
                )

            except Exception as e:
                st.error(f"Database loading error: {e}")
                st.stop()

            if kpis.empty or by_class.empty or hourly.empty:
                st.warning("No data available in PostgreSQL.")
                st.stop()

            # FILTERS

            st.subheader("Transaction Filters")

            col1, col2 = st.columns(2)

            with col1:

                min_hour = int(hourly["elapsed_hour"].min())
                max_hour = int(hourly["elapsed_hour"].max())

                selected_hours = st.slider(
                    "Elapsed Hour Range",
                    min_value=min_hour,
                    max_value=max_hour,
                    value=(min_hour, max_hour)
                )

            with col2:

                selected_category = st.selectbox(
                    "Transaction Category (Details)",
                    ["All", "Fraud", "Legitimate"]
                )

            filtered_hourly = hourly[
                (hourly["elapsed_hour"] >= selected_hours[0]) &
                (hourly["elapsed_hour"] <= selected_hours[1])
            ].copy()

            filtered_class = by_class.copy()

            if selected_category != "All":

                filtered_class = filtered_class[
                    filtered_class["transaction_category"]
                    == selected_category
                ]

            # FILTERED KPIs

            total_transactions = int(
                filtered_hourly["total_transactions"].sum()
            )

            fraud_transactions = int(
                filtered_hourly["fraud_transactions"].sum()
            )

            legitimate_transactions = (
                total_transactions - fraud_transactions
            )

            fraud_rate = (
                fraud_transactions / total_transactions * 100
                if total_transactions > 0 else 0
            )

            total_fraud_amount = float(
                filtered_hourly["fraud_amount"].sum()
            )

            average_fraud_amount = (
                total_fraud_amount / fraud_transactions
                if fraud_transactions > 0 else 0
            )

            # MAIN KPIs

            st.subheader("Fraud Performance")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Transactions",
                f"{total_transactions:,}"
            )

            col2.metric(
                "Fraud Transactions",
                f"{fraud_transactions:,}"
            )

            col3.metric(
                "Legitimate Transactions",
                f"{legitimate_transactions:,}"
            )

            col4.metric(
                "Fraud Rate",
                f"{fraud_rate:.3f}%"
            )

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Fraud Amount",
                f"{total_fraud_amount:,.2f}"
            )

            col2.metric(
                "Average Fraud Amount",
                f"{average_fraud_amount:,.2f}"
            )

            st.divider()

            # FRAUD VS LEGITIMATE

            st.subheader(
                "Fraud vs Legitimate Transactions"
            )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Distribution"
                )

                transaction_data = by_class.set_index(
                    "transaction_category"
                )[["total_transactions"]]

                st.bar_chart(
                    transaction_data,
                    color="#D8B56A"
                )

            with col2:

                st.markdown(
                    "#### Transaction Amount Comparison"
                )

                amount_data = by_class.set_index(
                    "transaction_category"
                )[["total_amount"]]

                st.bar_chart(
                    amount_data,
                    color="#4DAD85"
                )

            st.divider()

            # HOURLY ANALYSIS

            st.subheader("Elapsed Hour Analysis")

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transactions by Elapsed Hour"
                )

                transactions_chart = (
                    filtered_hourly.set_index(
                        "elapsed_hour"
                    )[["total_transactions"]]
                )

                st.bar_chart(
                    transactions_chart,
                    color="#D8B56A"
                )

            with col2:

                st.markdown(
                    "#### Fraud Transactions by Elapsed Hour"
                )

                fraud_chart = (
                    filtered_hourly.set_index(
                        "elapsed_hour"
                    )[["fraud_transactions"]]
                )

                st.bar_chart(
                    fraud_chart,
                    color="#E07878"
                )

            # FRAUD RATE

            st.subheader("Fraud Rate Evolution")

            fraud_rate_chart = (
                filtered_hourly.set_index(
                    "elapsed_hour"
                )[["fraud_rate_percent"]]
            )

            st.line_chart(
                fraud_rate_chart,
                color="#D8B56A"
            )

            st.divider()

            # TABLES

            st.subheader("Transaction Class Details")

            st.dataframe(
                filtered_class,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Hourly Transaction Details")

            st.dataframe(
                filtered_hourly,
                use_container_width=True,
                hide_index=True
            )

        # ==================================================
        # PAYSIM ANALYTICS
        # ==================================================

        elif dataset == "PaySim":

            st.title("PaySim Analytics")

            st.caption(
                "Financial Transactions & Fraud Intelligence"
            )

            # LOAD GOLD TABLES

            try:

                kpis = load_table(
                    "paysim", "kpis"
                )

                by_type = load_table(
                    "paysim", "by_type"
                )

                by_step = load_table(
                    "paysim", "by_step"
                )

            except Exception as e:

                st.error(
                    f"Database loading error: {e}"
                )
                st.stop()

            if kpis.empty or by_type.empty or by_step.empty:

                st.warning(
                    "No PaySim data available."
                )
                st.stop()

            # ======================================
            # KPI CALCULATIONS
            # ======================================

            total_transactions = int(
                kpis["total_transactions"].iloc[0]
            )

            total_fraud = int(
                kpis["fraud_transactions"].iloc[0]
            )

            total_legitimate = int(
                kpis["legitimate_transactions"].iloc[0]
            )

            fraud_rate = float(
                kpis["fraud_rate_percent"].iloc[0]
            )

            total_amount = float(
                kpis["total_amount"].iloc[0]
            )

            average_transaction = float(
                kpis["average_transaction_amount"].iloc[0]
            )

            total_fraud_amount = float(
                kpis["total_fraud_amount"].iloc[0]
            )

            average_fraud_amount = float(
                kpis["average_fraud_amount"].iloc[0]
            )

            flagged_fraud = int(
                kpis["flagged_fraud_transactions"].iloc[0]
            )

            # ======================================
            # MAIN KPIs
            # ======================================

            st.subheader("Transaction Performance")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Transactions",
                f"{total_transactions:,}"
            )

            col2.metric(
                "Fraud Transactions",
                f"{total_fraud:,}"
            )

            col3.metric(
                "Legitimate Transactions",
                f"{total_legitimate:,}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Fraud Rate",
                f"{fraud_rate:.3f}%"
            )

            col2.metric(
                "Total Transaction Amount",
                f"{total_amount:,.2f}"
            )

            col3.metric(
                "Average Transaction Amount",
                f"{average_transaction:,.2f}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Fraud Amount",
                f"{total_fraud_amount:,.2f}"
            )

            col2.metric(
                "Average Fraud Amount",
                f"{average_fraud_amount:,.2f}"
            )

            col3.metric(
                "Flagged Fraud Transactions",
                f"{flagged_fraud:,}"
            )

            st.divider()

            # ======================================
            # TRANSACTION TYPE FILTER
            # ======================================

            st.subheader("Transaction Type Analysis")

            selected_type = st.selectbox(
                "Select Transaction Type",
                ["All"] + sorted(
                    by_type["type"]
                    .dropna()
                    .unique()
                    .tolist()
                )
            )

            filtered_type = by_type.copy()

            if selected_type != "All":

                filtered_type = filtered_type[
                    filtered_type["type"] == selected_type
                ]

            # ======================================
            # TYPE CHARTS
            # ======================================

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transactions by Type"
                )

                type_transactions = (
                    filtered_type.set_index(
                        "type"
                    )[["total_transactions"]]
                )

                st.bar_chart(
                    type_transactions,
                    color="#D8B56A"
                )

            with col2:

                st.markdown(
                    "#### Transaction Amount by Type"
                )

                type_amount = (
                    filtered_type.set_index(
                        "type"
                    )[["total_amount"]]
                )

                st.bar_chart(
                    type_amount,
                    color="#4DAD85"
                )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Fraud Transactions by Type"
                )

                type_fraud = (
                    filtered_type.set_index(
                        "type"
                    )[["fraud_transactions"]]
                )

                st.bar_chart(
                    type_fraud,
                    color="#E07878"
                )

            with col2:

                st.markdown(
                    "#### Fraud Rate by Type"
                )

                type_rate = (
                    filtered_type.set_index(
                        "type"
                    )[["fraud_rate_percent"]]
                )

                st.bar_chart(
                    type_rate,
                    color="#D8B56A"
                )

            st.divider()

            # ======================================
            # STEP FILTER
            # ======================================

            st.subheader("Transaction Analysis by Step")

            min_step = int(
                by_step["step"].min()
            )

            max_step = int(
                by_step["step"].max()
            )

            selected_steps = st.slider(
                "Select Step Range",
                min_value=min_step,
                max_value=max_step,
                value=(min_step, max_step)
            )

            filtered_step = by_step[
                (by_step["step"] >= selected_steps[0]) &
                (by_step["step"] <= selected_steps[1])
            ].copy()

            # ======================================
            # STEP CHARTS
            # ======================================

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Volume by Step"
                )

                step_transactions = (
                    filtered_step.set_index(
                        "step"
                    )[["total_transactions"]]
                )

                st.line_chart(
                    step_transactions,
                    color="#D8B56A"
                )

            with col2:

                st.markdown(
                    "#### Fraud Transactions by Step"
                )

                step_fraud = (
                    filtered_step.set_index(
                        "step"
                    )[["fraud_transactions"]]
                )

                st.line_chart(
                    step_fraud,
                    color="#E07878"
                )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown(
                    "#### Transaction Amount by Step"
                )

                step_amount = (
                    filtered_step.set_index(
                        "step"
                    )[["total_amount"]]
                )

                st.line_chart(
                    step_amount,
                    color="#4DAD85"
                )

            with col2:

                st.markdown(
                    "#### Fraud Rate by Step"
                )

                step_rate = (
                    filtered_step.set_index(
                        "step"
                    )[["fraud_rate_percent"]]
                )

                st.line_chart(
                    step_rate,
                    color="#D8B56A"
                )

            st.divider()

            # ======================================
            # DATA TABLES
            # ======================================

            st.subheader("Transaction Type Details")

            st.dataframe(
                filtered_type,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Step Details")

            st.dataframe(
                filtered_step,
                use_container_width=True,
                hide_index=True
            )



    # ==================================================
    # PAGE 3 - MACHINE LEARNING
    # ==================================================

    render_banking_analytics()


elif page == "Machine Learning":

    st.title("Machine Learning")
    st.caption(
        "Model Registry, Performance Evaluation & Model Intelligence"
    )

    st.divider()

    # ==============================================
    # MODEL REGISTRY
    # ==============================================

    model_specs = [
        {
            "name": "Bank Marketing",
            "task": "Customer Subscription Prediction",
            "path": Path("models/bank_marketing_rf.pkl"),
            "threshold": 0.23,
            "algorithm": "Random Forest",
            "features": 15,
            "preprocessor": "Available"
        },
        {
            "name": "Credit Card Fraud",
            "task": "Fraudulent Transaction Detection",
            "path": Path("models/random_forest_smote.joblib"),
            "threshold": 0.14,
            "algorithm": "Random Forest + SMOTE",
            "features": 30,
            "preprocessor": "SMOTE applied during training"
        },
        {
            "name": "PaySim",
            "task": "Mobile Money Fraud Detection",
            "path": Path("models/random_forest_paysim.pkl"),
            "threshold": 0.70,
            "algorithm": "Random Forest",
            "features": 7,
            "preprocessor": "Available"
        }
    ]

    # ==============================================
    # MODEL EVALUATION RESULTS
    # ==============================================

    evaluation_data = pd.DataFrame([
        {
            "Dataset": "Bank Marketing",
            "Model": "Random Forest",
            "Accuracy": 0.7513,
            "Precision": 0.2772,
            "Recall": 0.6994,
            "F1-score": 0.3968,
            "ROC-AUC": 0.7894,
            "PR-AUC": 0.4250,
            "Threshold": 0.23
        },
        {
            "Dataset": "Credit Card Fraud",
            "Model": "Random Forest + SMOTE",
            "Accuracy": 0.9987,
            "Precision": 0.5630,
            "Recall": 0.8000,
            "F1-score": 0.6600,
            "ROC-AUC": 0.9515,
            "PR-AUC": 0.7988,
            "Threshold": 0.14
        },
        {
            "Dataset": "PaySim",
            "Model": "Random Forest",
            "Accuracy": 0.9997,
            "Precision": 0.9634,
            "Recall": 0.7687,
            "F1-score": 0.8551,
            "ROC-AUC": 0.9986,
            "PR-AUC": 0.8817,
            "Threshold": 0.70
        }
    ])

    # ==============================================
    # REGISTRY SUMMARY
    # ==============================================

    st.subheader("Model Registry")

    loaded_count = sum(
        spec["path"].exists()
        for spec in model_specs
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Registered Models", 3)
    col2.metric("Model Artifacts Found", loaded_count)
    col3.metric("Prediction Tasks", 3)

    st.divider()

    # ==============================================
    # MODEL CARDS
    # ==============================================

    st.subheader("Registered Models")

    cards = st.columns(3)

    for index, spec in enumerate(model_specs):

        with cards[index]:

            st.markdown(f"### {spec['name']}")
            st.caption(spec["task"])

            if spec["path"].exists():
                st.success("Model Artifact Available")
            else:
                st.error("Model Artifact Missing")

            st.write(f"**Algorithm:** {spec['algorithm']}")
            st.write(f"**Features:** {spec['features']}")
            st.write(f"**Threshold:** {spec['threshold']:.0%}")
            st.write(f"**Preprocessor:** {spec['preprocessor']}")

            st.caption(
                f"Artifact: {spec['path'].as_posix()}"
            )

    st.divider()

    # ==============================================
    # MODEL PERFORMANCE EVALUATION
    # ==============================================

    st.subheader("Model Performance Evaluation")

    st.caption(
        "Evaluation results obtained from the trained models "
        "using their respective test datasets."
    )

    selected_evaluation = st.selectbox(
        "Select Model",
        evaluation_data["Dataset"].tolist()
    )

    selected_result = evaluation_data[
        evaluation_data["Dataset"] == selected_evaluation
    ].iloc[0]

    st.markdown("### Performance Indicators")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Accuracy",
        f"{selected_result['Accuracy']:.2%}"
    )

    col2.metric(
        "Precision",
        f"{selected_result['Precision']:.2%}"
    )

    col3.metric(
        "Recall",
        f"{selected_result['Recall']:.2%}"
    )

    col4.metric(
        "F1-score",
        f"{selected_result['F1-score']:.2%}"
    )

    col5.metric(
        "ROC-AUC",
        f"{selected_result['ROC-AUC']:.4f}"
    )

    st.metric(
        "PR-AUC",
        f"{selected_result['PR-AUC']:.4f}"
    )

    st.divider()

    # ==============================================
    # PERFORMANCE COMPARISON
    # ==============================================

    st.subheader("Performance Comparison")

    comparison_metrics = [
        "Accuracy",
        "Precision",
        "Recall",
        "F1-score",
        "ROC-AUC",
        "PR-AUC"
    ]

    comparison_chart = evaluation_data.set_index(
        "Dataset"
    )[comparison_metrics]

    st.bar_chart(
        comparison_chart,
        height=450
    )

    st.divider()

    # ==============================================
    # DETAILED EVALUATION RESULTS
    # ==============================================

    st.subheader("Detailed Evaluation Results")

    display_evaluation = evaluation_data.copy()

    for metric in comparison_metrics:
        display_evaluation[metric] = (
            display_evaluation[metric] * 100
        ).round(2).astype(str) + "%"

    display_evaluation["Threshold"] = (
        display_evaluation["Threshold"] * 100
    ).round(2).astype(str) + "%"

    st.dataframe(
        display_evaluation,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # ==============================================
    # THRESHOLD ANALYSIS
    # ==============================================

    st.subheader("Decision Threshold Analysis")

    threshold_data = evaluation_data[
        [
            "Dataset",
            "Threshold",
            "Precision",
            "Recall",
            "F1-score"
        ]
    ].copy()

    for metric in [
        "Threshold",
        "Precision",
        "Recall",
        "F1-score"
    ]:
        threshold_data[metric] = (
            threshold_data[metric] * 100
        ).round(2)

    st.dataframe(
        threshold_data,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Thresholds are selected according to the optimization "
        "strategy used during model development."
    )

    st.divider()

    # ==============================================
    # MACHINE LEARNING WORKFLOW
    # ==============================================

    st.subheader("BANKWISE Machine Learning Workflow")

    workflow_cols = st.columns(4)

    workflow_steps = [
        (
            "01 Â· Data Preparation",
            "Data cleaning, encoding and preprocessing."
        ),
        (
            "02 Â· Model Training",
            "Random Forest training and SMOTE balancing."
        ),
        (
            "03 Â· Model Evaluation",
            "Performance measurement and threshold optimization."
        ),
        (
            "04 Â· Prediction",
            "Fraud detection and customer subscription prediction."
        )
    ]

    for col, (title, description) in zip(
        workflow_cols,
        workflow_steps
    ):
        with col:
            st.markdown(f"**{title}**")
            st.caption(description)

    st.divider()



# ==================================================
# PAGE 4 - PREDICTION CENTER
# ==================================================

elif page == "Prediction Center":

    st.title("Prediction Center")

    st.caption(
        "Run real-time predictions using the BANKWISE machine learning models."
    )

    st.divider()

    selected_model = st.selectbox(
        "Select Prediction Model",
        ["Bank Marketing", "Credit Card Fraud", "PaySim Fraud"],
        key="prediction_model"
    )

    st.divider()

    # ==================================================
    # BANK MARKETING PREDICTION
    # ==================================================

    if selected_model == "Bank Marketing":

        st.subheader("Customer Subscription Prediction")
        st.caption("Enter customer and campaign information to estimate the probability of subscription.")

        with st.form("bank_marketing_prediction_form"):
            col1, col2, col3 = st.columns(3)

            with col1:
                age = st.number_input("Age", min_value=18, max_value=100, value=35, step=1)
                job = st.selectbox("Job", [
                    "admin.", "blue-collar", "entrepreneur", "housemaid",
                    "management", "retired", "self-employed", "services",
                    "student", "technician", "unemployed", "unknown"
                ])
                marital = st.selectbox("Marital Status", ["divorced", "married", "single"])
                education = st.selectbox("Education", ["primary", "secondary", "tertiary", "unknown"])
                default = st.selectbox("Credit in Default", ["no", "yes"])

            with col2:
                balance = st.number_input("Account Balance", value=1000.0, step=100.0)
                housing = st.selectbox("Housing Loan", ["no", "yes"])
                loan = st.selectbox("Personal Loan", ["no", "yes"])
                contact = st.selectbox("Contact Type", ["cellular", "telephone", "unknown"])
                day = st.number_input("Last Contact Day", min_value=1, max_value=31, value=15, step=1)

            with col3:
                month = st.selectbox("Last Contact Month", [
                    "jan", "feb", "mar", "apr", "may", "jun",
                    "jul", "aug", "sep", "oct", "nov", "dec"
                ])
                campaign = st.number_input("Contacts During This Campaign", min_value=1, value=1, step=1)
                pdays = st.number_input("Days Since Previous Contact", min_value=-1, value=-1, step=1)
                previous = st.number_input("Previous Contacts", min_value=0, value=0, step=1)
                poutcome = st.selectbox("Previous Campaign Outcome", ["failure", "other", "success", "unknown"])

            submitted = st.form_submit_button("Predict Subscription", use_container_width=True)

        if submitted:
            input_data = {
                "age": age,
                "job": job,
                "marital": marital,
                "education": education,
                "default": default,
                "balance": balance,
                "housing": housing,
                "loan": loan,
                "contact": contact,
                "day": day,
                "month": month,
                "campaign": campaign,
                "pdays": pdays,
                "previous": previous,
                "poutcome": poutcome
            }

            try:
                result = predict_bank_marketing(input_data)
                st.divider()
                st.subheader("Prediction Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Predicted Class", result["label"])
                col2.metric("Subscription Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")
                if result["prediction"] == 1:
                    st.success("The model predicts that this customer is likely to subscribe.")
                else:
                    st.info("The model predicts that this customer is unlikely to subscribe.")
            except Exception as e:
                st.error(f"Prediction error: {e}")

    # ==================================================
    # CREDIT CARD FRAUD PREDICTION
    # ==================================================

    elif selected_model == "Credit Card Fraud":

        st.subheader("Credit Card Transaction Fraud Detection")
        st.caption(
            "Enter the transaction features used by the trained model. "
            "The form loads the exact feature names and order from the model bundle."
        )

        try:
            credit_card_bundle = load_credit_card()
            credit_card_features = list(credit_card_bundle["feature_names"])
        except Exception as e:
            st.error(f"Could not load Credit Card model features: {e}")
            st.stop()

        with st.form("credit_card_prediction_form"):
            st.markdown("#### Transaction Features")
            feature_values = {}
            feature_columns = st.columns(4)

            for index, feature_name in enumerate(credit_card_features):
                with feature_columns[index % 4]:
                    if feature_name == "Time":
                        default_value = 0.0
                        step_value = 1.0
                    elif feature_name == "Amount":
                        default_value = 100.0
                        step_value = 1.0
                    else:
                        default_value = 0.0
                        step_value = 0.1

                    feature_values[feature_name] = st.number_input(
                        feature_name,
                        value=float(default_value),
                        step=float(step_value),
                        format="%.6f",
                        key=f"credit_card_feature_{feature_name}"
                    )

            submitted = st.form_submit_button(
                "Detect Fraud", use_container_width=True
            )

        if submitted:
            try:
                result = predict_credit_card(feature_values)
                st.divider()
                st.subheader("Fraud Detection Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Transaction Status", result["label"])
                col2.metric("Fraud Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")

                if result["prediction"] == 1:
                    st.error(
                        "Warning: the model classifies this transaction "
                        "as potentially fraudulent."
                    )
                else:
                    st.success(
                        "The model classifies this transaction as legitimate."
                    )
            except Exception as e:
                st.error(f"Prediction error: {e}")

    # ==================================================
    # PAYSIM FRAUD PREDICTION
    # ==================================================

    elif selected_model == "PaySim Fraud":

        st.subheader("PaySim Transaction Fraud Detection")
        st.caption("Enter the transaction details to evaluate its fraud probability.")

        with st.form("paysim_prediction_form"):
            col1, col2 = st.columns(2)

            with col1:
                step = st.number_input("Step", min_value=1, value=1, step=1)
                transaction_type = st.selectbox(
                    "Transaction Type", ["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
                )
                amount = st.number_input("Transaction Amount", min_value=0.0, value=1000.0, step=100.0)
                oldbalance_org = st.number_input("Origin Old Balance", min_value=0.0, value=5000.0, step=100.0)

            with col2:
                newbalance_orig = st.number_input("Origin New Balance", min_value=0.0, value=4000.0, step=100.0)
                oldbalance_dest = st.number_input("Destination Old Balance", min_value=0.0, value=0.0, step=100.0)
                newbalance_dest = st.number_input("Destination New Balance", min_value=0.0, value=1000.0, step=100.0)

            submitted = st.form_submit_button("Detect Fraud", use_container_width=True)

        if submitted:
            input_data = {
                "step": step,
                "type": transaction_type,
                "amount": amount,
                "oldbalanceOrg": oldbalance_org,
                "newbalanceOrig": newbalance_orig,
                "oldbalanceDest": oldbalance_dest,
                "newbalanceDest": newbalance_dest
            }

            try:
                result = predict_paysim(input_data)
                st.divider()
                st.subheader("Fraud Detection Result")
                col1, col2, col3 = st.columns(3)
                col1.metric("Transaction Status", result["label"])
                col2.metric("Fraud Probability", f"{result['probability']:.2%}")
                col3.metric("Decision Threshold", f"{result['threshold']:.2%}")
                if result["prediction"] == 1:
                    st.error("Warning: the model classifies this transaction as potentially fraudulent.")
                else:
                    st.success("The model classifies this transaction as legitimate.")
            except Exception as e:
                st.error(f"Prediction error: {e}")


# ==================================================

# ==================================================
# PAGE 5 - UPLOAD NEW DATA
# ==================================================

elif page == "Upload New Data":

    st.title("Data Import Center")
    st.caption("Upload, preview and validate banking datasets.")

    st.divider()

    col1, col2, col3 = st.columns(3)

    col1.metric("Supported Formats", "CSV / Excel")
    col2.metric(
        "Upload Status",
        "Ready" if "uploaded_df" not in st.session_state else "Data Loaded"
    )
    col3.metric(
        "Rows Imported",
        f"{len(st.session_state['uploaded_df']):,}"
        if "uploaded_df" in st.session_state else "0"
    )

    st.divider()

    st.subheader("Upload Dataset")

    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        key="bankwise_upload"
    )

    if uploaded_file is not None:

        try:
            if uploaded_file.name.lower().endswith(".csv"):
                uploaded_df = pd.read_csv(uploaded_file)
            else:
                uploaded_df = pd.read_excel(uploaded_file)

            st.session_state["uploaded_df"] = uploaded_df.copy()
            st.session_state["uploaded_filename"] = uploaded_file.name

            st.success("Dataset uploaded successfully.")

        except Exception as e:
            st.error(f"File reading error: {e}")

    if "uploaded_df" in st.session_state:

        df = st.session_state["uploaded_df"]

        st.divider()
        st.subheader("Dataset Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Rows", f"{len(df):,}")
        col2.metric("Total Columns", f"{len(df.columns):,}")
        col3.metric("Missing Values", f"{int(df.isna().sum().sum()):,}")
        col4.metric("Duplicate Rows", f"{int(df.duplicated().sum()):,}")

        st.divider()

        st.subheader("Data Preview")

        st.dataframe(
            df.head(100),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Column Information")

        column_info = pd.DataFrame({
            "Column": df.columns,
            "Data Type": df.dtypes.astype(str).values,
            "Missing Values": df.isna().sum().values,
            "Unique Values": df.nunique().values
        })

        st.dataframe(
            column_info,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Data Validation")

        if df.empty:
            st.error("The uploaded dataset is empty.")

        elif len(df.columns) == 0:
            st.error("No columns detected.")

        else:
            st.success("Dataset structure is valid.")

            if df.isna().sum().sum() > 0:
                st.warning("Missing values detected. Use ETL Automation to clean them.")
            else:
                st.success("No missing values detected.")

            if df.duplicated().sum() > 0:
                st.warning("Duplicate records detected.")
            else:
                st.success("No duplicate records detected.")

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            csv_data = df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Dataset as CSV",
                data=csv_data,
                file_name="bankwise_dataset.csv",
                mime="text/csv",
                use_container_width=True
            )

        with col2:
            if st.button("Clear Uploaded Dataset", use_container_width=True):
                st.session_state.pop("uploaded_df", None)
                st.session_state.pop("uploaded_filename", None)
                st.rerun()




# ==================================================
# PAGE 6 - ETL AUTOMATION
# ==================================================

elif page == "ETL Automation":

    st.title("ETL Automation Center")
    st.caption("Extract, Transform and Prepare Banking Data.")

    st.divider()

    silver_dir = Path(__file__).resolve().parents[2] / "data" / "silver"

    datasets = {
        "Bank Marketing": ("bank_marketing_clean.csv", ";", None),
        "Credit Card Fraud": ("creditcard_clean.csv", ",", None),
        "PaySim": ("paysim_clean.csv", ",", 100_000),
    }

    source_options = list(datasets.keys())

    if "uploaded_df" in st.session_state:
        source_options.append("Uploaded Dataset")

    selected_source = st.selectbox(
        "Select Source Dataset",
        source_options
    )

    if selected_source == "Uploaded Dataset":
        source_df = st.session_state["uploaded_df"].copy()
        source_description = "Manually uploaded dataset"
    else:
        filename, separator, row_limit = datasets[selected_source]
        source_path = silver_dir / filename

        if not source_path.exists():
            st.error(f"Dataset file not found: {filename}")
            st.stop()

        @st.cache_data(show_spinner="Loading dataset...")
        def load_etl_source(path, sep, limit):
            return pd.read_csv(path, sep=sep, nrows=limit)

        try:
            source_df = load_etl_source(
                str(source_path), separator, row_limit
            )
            source_description = filename
        except Exception as e:
            st.error(f"Dataset loading error: {e}")
            st.stop()

        if row_limit:
            st.info(
                "PaySim interactive ETL uses the first 100,000 rows "
                "to avoid loading the entire 499 MB file into memory. "
                "The original Silver dataset is not modified."
            )

    st.success(f"Source loaded: {selected_source}")

    st.subheader("ETL Pipeline Overview")

    workflow_cols = st.columns(3)
    workflow_cols[0].markdown("### 01 | EXTRACT")
    workflow_cols[0].caption("Load data from Silver or uploaded files.")

    workflow_cols[1].markdown("### 02 | TRANSFORM")
    workflow_cols[1].caption("Clean and prepare the dataset.")

    workflow_cols[2].markdown("### 03 | LOAD")
    workflow_cols[2].caption("Export the processed result.")

    st.divider()

    st.subheader("Source Dataset")

    col1, col2, col3 = st.columns(3)

    col1.metric("Source Rows", f"{len(source_df):,}")
    col2.metric("Source Columns", f"{len(source_df.columns):,}")
    col3.metric(
        "Source Duplicates",
        f"{source_df.duplicated().sum():,}"
    )

    st.caption(f"Source: {source_description}")

    st.divider()
    st.subheader("Transformation Configuration")

    remove_duplicates = st.checkbox(
        "Remove duplicate records", value=True
    )

    remove_empty_columns = st.checkbox(
        "Remove completely empty columns", value=True
    )

    clean_column_names = st.checkbox(
        "Clean column names", value=True
    )

    missing_strategy = st.selectbox(
        "Missing Values Strategy",
        [
            "Keep missing values",
            "Remove rows with missing values",
            "Fill numeric values with median",
            "Fill numeric values with 0",
            "Fill missing values with Unknown"
        ]
    )

    st.divider()

    if st.button(
        "Run ETL Pipeline",
        type="primary",
        use_container_width=True
    ):

        transformed_df = source_df.copy()

        try:
            if clean_column_names:
                transformed_df.columns = [
                    str(col).strip().replace(" ", "_")
                    for col in transformed_df.columns
                ]

            if remove_empty_columns:
                transformed_df = transformed_df.dropna(
                    axis=1, how="all"
                )

            if remove_duplicates:
                transformed_df = transformed_df.drop_duplicates()

            if missing_strategy == "Remove rows with missing values":
                transformed_df = transformed_df.dropna()

            elif missing_strategy == "Fill numeric values with median":
                numeric_columns = transformed_df.select_dtypes(
                    include="number"
                ).columns

                for col in numeric_columns:
                    median_value = transformed_df[col].median()
                    if pd.notna(median_value):
                        transformed_df[col] = transformed_df[col].fillna(
                            median_value
                        )

            elif missing_strategy == "Fill numeric values with 0":
                numeric_columns = transformed_df.select_dtypes(
                    include="number"
                ).columns

                transformed_df[numeric_columns] = (
                    transformed_df[numeric_columns].fillna(0)
                )

            elif missing_strategy == "Fill missing values with Unknown":
                transformed_df = transformed_df.fillna("Unknown")

            st.session_state["etl_result"] = transformed_df
            st.session_state["etl_source_rows"] = len(source_df)
            st.session_state["etl_source_name"] = selected_source

            st.success("ETL Pipeline executed successfully!")

        except Exception as e:
            st.error(f"ETL Pipeline Error: {e}")

    if "etl_result" in st.session_state:

        result_df = st.session_state["etl_result"]

        st.divider()
        st.subheader("ETL Execution Results")

        st.caption(
            f"Processed source: {st.session_state.get('etl_source_name', 'Dataset')}"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Rows Before",
            f"{st.session_state['etl_source_rows']:,}"
        )

        col2.metric("Rows After", f"{len(result_df):,}")

        col3.metric(
            "Duplicates Remaining",
            f"{result_df.duplicated().sum():,}"
        )

        col4.metric(
            "Missing Values Remaining",
            f"{result_df.isna().sum().sum():,}"
        )

        st.divider()
        st.subheader("Transformed Dataset")

        st.dataframe(
            result_df.head(100),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Processed Dataset",
            data=result_df.to_csv(index=False).encode("utf-8"),
            file_name="bankwise_processed_data.csv",
            mime="text/csv",
            use_container_width=True
        )


# ==================================================
# PAGE 7 - POWER BI INTEGRATION
# ==================================================

elif page == "Power BI Integration":

    st.title("Power BI Refresh Integration")

    st.caption(
        "Integration between BANKWISE and Power BI Desktop."
    )

    st.divider()

    st.success("Power BI refresh integration is implemented.")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Refresh Automation")
        st.markdown("""
        - Power Automate Desktop integration
        - Refresh triggered after successful Gold processing
        - Flow: `BANKWISE_POWERBI_REFRESH`
        """)

    with col2:
        st.subheader("Data Warehouse")
        st.markdown("""
        - PostgreSQL Data Warehouse
        - Three integrated datasets
        - Eight Gold analytical tables
        """)

    st.divider()

    st.subheader("Integration Workflow")

    st.markdown("""
    1. New CSV files are detected by BANKWISE.
    2. Data validation and batch predictions are executed.
    3. Gold analytical tables are refreshed.
    4. Power Automate Desktop launches the Power BI refresh flow.
    """)

    st.info(
        "Power BI Desktop must be open for the desktop automation "
        "to perform the refresh."
    )

    st.caption(
        "Integration and Desktop refresh were tested successfully."
    )


# PAGE 8 - MONITORING & TESTING
# ==================================================

elif page == "Monitoring & Testing":

    st.title("Monitoring & Testing")

    st.caption(
        "Live monitoring of incoming files, batch predictions "
        "and PostgreSQL processing activity."
    )

    st.divider()

    def render_monitoring():

        st.subheader("System Monitoring")

        try:
            with engine.connect() as connection:

                database_status = connection.execute(
                    text("""
                        SELECT
                            current_database() AS database_name,
                            current_user AS database_user,
                            NOW() AS checked_at
                    """)
                ).mappings().one()

                files_summary = pd.read_sql_query(
                    text("""
                        SELECT
                            COUNT(*) AS total_files,
                            COUNT(*) FILTER (WHERE status = 'pending') AS pending_files,
                            COUNT(*) FILTER (WHERE status = 'processing') AS processing_files,
                            COUNT(*) FILTER (WHERE status = 'completed') AS completed_files,
                            COUNT(*) FILTER (WHERE status = 'failed') AS failed_files,
                            COALESCE(SUM(total_rows), 0) AS total_rows,
                            COALESCE(SUM(processed_rows), 0) AS processed_rows
                        FROM public.processed_files
                    """),
                    connection
                )

                recent_files = pd.read_sql_query(
                    text("""
                        SELECT
                            file_id, dataset_name, file_name, status,
                            total_rows, processed_rows, error_message,
                            created_at, started_at, completed_at
                        FROM public.processed_files
                        ORDER BY created_at DESC
                        LIMIT 100
                    """),
                    connection
                )

                prediction_summaries = []
                evaluation_summaries = []

                prediction_schemas = [
                    ("Bank Marketing", "bank_marketing"),
                    ("Credit Card Fraud", "creditcard"),
                    ("PaySim", "paysim"),
                ]

                for dataset_label, schema_name in prediction_schemas:

                    prediction_row = connection.execute(
                        text(f'''
                            SELECT
                                COUNT(*) AS total_predictions,
                                COUNT(*) FILTER (
                                    WHERE actual_label IS NOT NULL
                                ) AS labeled_predictions,
                                MAX(created_at) AS last_prediction
                            FROM "{schema_name}".predictions
                        ''')
                    ).mappings().one()

                    prediction_summaries.append({
                        "Dataset": dataset_label,
                        "Predictions": int(prediction_row["total_predictions"] or 0),
                        "With Actual Label": int(prediction_row["labeled_predictions"] or 0),
                        "Last Prediction": prediction_row["last_prediction"],
                    })

                    evaluation_row = connection.execute(
                        text(f'''
                            SELECT
                                COUNT(*) AS labeled_rows,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = prediction::text
                                ) AS correct_predictions,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '1'
                                      AND prediction::text = '1'
                                ) AS true_positive,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '0'
                                      AND prediction::text = '1'
                                ) AS false_positive,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '0'
                                      AND prediction::text = '0'
                                ) AS true_negative,
                                COUNT(*) FILTER (
                                    WHERE actual_label::text = '1'
                                      AND prediction::text = '0'
                                ) AS false_negative
                            FROM "{schema_name}".predictions
                            WHERE actual_label IS NOT NULL
                        ''')
                    ).mappings().one()

                    labeled = int(evaluation_row["labeled_rows"] or 0)
                    tp = int(evaluation_row["true_positive"] or 0)
                    fp = int(evaluation_row["false_positive"] or 0)
                    tn = int(evaluation_row["true_negative"] or 0)
                    fn = int(evaluation_row["false_negative"] or 0)

                    if labeled:
                        accuracy = (tp + tn) / labeled
                        precision = tp / (tp + fp) if (tp + fp) else 0.0
                        recall = tp / (tp + fn) if (tp + fn) else 0.0
                        f1_score = (
                            2 * precision * recall / (precision + recall)
                            if (precision + recall) else 0.0
                        )

                        evaluation_summaries.append({
                            "Dataset": dataset_label,
                            "Labeled Rows": labeled,
                            "Accuracy": accuracy,
                            "Precision": precision,
                            "Recall": recall,
                            "F1-score": f1_score,
                        })

        except Exception as e:
            st.error(f"Monitoring database error: {e}")
            st.caption(
                "Verify PostgreSQL access and the processed_files and predictions tables."
            )
            return

        summary = files_summary.iloc[0]

        col1, col2, col3 = st.columns(3)
        col1.metric("Database", database_status["database_name"])
        col2.metric("Connection User", database_status["database_user"])
        col3.metric(
            "Last Check",
            pd.Timestamp(database_status["checked_at"]).strftime("%H:%M:%S")
        )

        st.divider()
        st.subheader("Incoming Files")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Files", f"{int(summary['total_files']):,}")
        col2.metric("Pending", f"{int(summary['pending_files']):,}")
        col3.metric("Processing", f"{int(summary['processing_files']):,}")
        col4.metric("Failed", f"{int(summary['failed_files']):,}")

        col1, col2, col3 = st.columns(3)
        col1.metric("Completed Files", f"{int(summary['completed_files']):,}")
        col2.metric("Total Rows", f"{int(summary['total_rows']):,}")
        col3.metric("Processed Rows", f"{int(summary['processed_rows']):,}")

        st.divider()
        st.subheader("File Processing Status")

        status_data = pd.DataFrame({
            "Status": ["Pending", "Processing", "Completed", "Failed"],
            "Files": [
                int(summary["pending_files"]),
                int(summary["processing_files"]),
                int(summary["completed_files"]),
                int(summary["failed_files"]),
            ],
        }).set_index("Status")

        st.bar_chart(status_data, color="#D8B56A")

        st.subheader("Recent Incoming Files")

        if recent_files.empty:
            st.info("No incoming files have been registered yet.")
        else:
            st.dataframe(recent_files, use_container_width=True, hide_index=True)

            failed_files = recent_files[
                recent_files["status"].astype(str).str.lower() == "failed"
            ]

            if not failed_files.empty:
                st.subheader("Processing Errors")
                st.dataframe(
                    failed_files[
                        ["file_id", "dataset_name", "file_name", "error_message"]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

        st.divider()
        st.subheader("Prediction Monitoring")

        prediction_df = pd.DataFrame(prediction_summaries)
        st.dataframe(prediction_df, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Model Evaluation")

        if evaluation_summaries:
            evaluation_df = pd.DataFrame(evaluation_summaries)

            for metric in ["Accuracy", "Precision", "Recall", "F1-score"]:
                evaluation_df[metric] = (
                    evaluation_df[metric] * 100
                ).round(2).astype(str) + "%"

            st.caption(
                "Metrics use only rows with an actual_label. "
                "The positive class is assumed to be 1."
            )
            st.dataframe(
                evaluation_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "Evaluation is unavailable because no prediction rows "
                "contain actual_label values."
            )

        st.divider()
        st.caption(
            "Monitoring reads existing PostgreSQL tables; "
            "it does not create duplicate tables."
        )

    if hasattr(st, "fragment"):
        @st.fragment(run_every=10)
        def monitoring_fragment():
            render_monitoring()

        monitoring_fragment()
        st.caption("Automatic refresh: every 10 seconds.")
    else:
        st.warning(
            "Automatic refresh requires a Streamlit version supporting "
            "st.fragment. Monitoring remains available after a manual rerun."
        )
        render_monitoring()


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "BANKWISE Â© 2026 | Intelligent Banking Analytics"
)

