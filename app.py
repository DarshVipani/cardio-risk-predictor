import streamlit as st
import pickle
import pandas as pd
import plotly.graph_objects as go
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import io
from datetime import datetime

# ======================================================
# PAGE CONFIG
# ======================================================
st.set_page_config(page_title="AI Cardio Risk Assessment", layout="centered")

# ======================================================
# LOAD MODEL (CACHED)
# ======================================================
@st.cache_resource
def load_model():
    with open("model.pkl", "rb") as f:
        data = pickle.load(f)
    return data["model"], data["scaler"]

model, scaler = load_model()

# ======================================================
# SESSION STATE
# ======================================================
if "history" not in st.session_state:
    st.session_state.history = []

if "pdf" not in st.session_state:
    st.session_state.pdf = None

# ======================================================
# HERO
# ======================================================
st.markdown("""
<div style="padding:25px;border-radius:14px;
background:linear-gradient(135deg,#ff6b6b,#feca57);
color:white">
<h2>🫀 AI Cardio Risk Assessment</h2>
<p>Early detection saves lives. Personalized cardiovascular risk & lifestyle guidance.</p>
</div>
""", unsafe_allow_html=True)

st.info("⚠️ This tool is for awareness only. Always consult a cardiologist.")
st.divider()

# ======================================================
# PATIENT INPUT
# ======================================================
st.subheader("🧍 Patient Information")

c1, c2 = st.columns(2)

with c1:
    age = st.number_input("Age", 1, 120)
    height = st.number_input("Height (cm)", 100, 250)
    weight = st.number_input("Weight (kg)", 30, 200)

with c2:
    gender_text = st.selectbox("Gender", ["Female", "Male"])
    ap_hi = st.number_input("Systolic BP (mmHg)", 80, 250)
    ap_lo = st.number_input("Diastolic BP (mmHg)", 50, 200)

gender = 0 if gender_text == "Female" else 1
bmi = weight / ((height / 100) ** 2)
st.metric("📐 BMI", f"{bmi:.1f}")

st.divider()

# ======================================================
# LIFESTYLE & MEDICAL FACTORS
# ======================================================
st.subheader("🧪 Lifestyle & Medical Factors")

c3, c4 = st.columns(2)

with c3:
    cholesterol = st.selectbox("Cholesterol", [1, 2, 3],
        format_func=lambda x: {1:"Normal",2:"Above Normal",3:"High"}[x])
    gluc = st.selectbox("Glucose", [1, 2, 3],
        format_func=lambda x: {1:"Normal",2:"Above Normal",3:"High"}[x])

with c4:
    smoke = st.selectbox("Smoking", [0,1], format_func=lambda x: "No" if x==0 else "Yes")
    alco = st.selectbox("Alcohol", [0,1], format_func=lambda x: "No" if x==0 else "Yes")
    active = st.selectbox("Physically Active", [0,1], format_func=lambda x: "No" if x==0 else "Yes")

# ======================================================
# INPUT DATAFRAME
# ======================================================
input_df = pd.DataFrame([{
    "age": age, "gender": gender, "height": height, "weight": weight,
    "ap_hi": ap_hi, "ap_lo": ap_lo,
    "cholesterol": cholesterol, "gluc": gluc,
    "smoke": smoke, "alco": alco, "active": active
}])

# ======================================================
# AI ANALYSIS
# ======================================================
def lifestyle_advice(x, bmi):
    tips = []
    if x["smoke"] == 1:
        tips.append("Smoking significantly increases cardiovascular risk.")
    if x["active"] == 0:
        tips.append("Low physical activity contributes to higher heart risk.")
    if x["ap_hi"] >= 140 or x["ap_lo"] >= 90:
        tips.append("High blood pressure strains the heart.")
    if x["cholesterol"] >= 2:
        tips.append("High cholesterol increases artery blockage risk.")
    if bmi >= 25:
        tips.append("Excess weight increases heart workload.")
    if not tips:
        tips.append("All indicators are within healthy ranges.")
    return tips


# ======================================================
# RISK LEVEL
# ======================================================
def explain_risk(prob):
    if prob < 30:
        return "🟢 Low Risk", "Low cardiovascular risk. Maintain healthy habits."
    elif prob < 70:
        return "🟠 Moderate Risk", "Moderate risk. Lifestyle improvement recommended."
    else:
        return "🔴 High Risk", "High risk. Immediate medical attention advised."

# ======================================================
# PDF
# ======================================================
def generate_pdf(data, prob, level, advice, doctor_remark):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)

    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(300, 800, "CARDIOLOGY HEALTH REPORT")

    c.setFont("Helvetica", 10)
    c.drawCentredString(300, 785, "AI-Based Cardiovascular Risk Assessment")
    c.drawString(40, 760, f"Report Date: {datetime.now().strftime('%d %b %Y %I:%M %p')}")

    label_map = {
        "age": "Age (years)",
        "gender": "Gender",
        "height": "Height (cm)",
        "weight": "Weight (kg)",
        "ap_hi": "Systolic BP (mmHg)",
        "ap_lo": "Diastolic BP (mmHg)",
        "cholesterol": "Cholesterol Level",
        "gluc": "Glucose Level",
        "smoke": "Smoking",
        "alco": "Alcohol Intake",
        "active": "Physical Activity"
    }

    y = 730
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Patient Details")
    y -= 20

    c.setFont("Helvetica", 11)
    for k, v in data.items():
        label = label_map.get(k, k)
        value = "Male" if k == "gender" and v == 1 else "Female" if k == "gender" else v
        c.drawString(40, y, f"{label:22}: {value}")
        y -= 16

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Risk Summary")
    y -= 20

    c.setFont("Helvetica", 11)
    c.drawString(40, y, f"Risk Probability: {prob:.2f}%")
    y -= 16
    c.drawString(40, y, f"Risk Level: {level}")

    y -= 20
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Lifestyle Recommendations")
    y -= 20

    c.setFont("Helvetica", 11)
    for tip in advice:
        c.drawString(50, y, f"- {tip}")
        y -= 16

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Doctor Remarks")
    y -= 20

    c.setFont("Helvetica", 11)
    c.drawString(40, y, doctor_remark)

    c.setFont("Helvetica-Oblique", 9)
    c.drawString(40, 50, "This report is AI-generated and does not replace professional medical advice.")

    c.save()
    buffer.seek(0)
    return buffer

# ======================================================
# PREDICTION
# ======================================================
st.subheader("🔍 Prediction")

if st.button("🚀 Predict Risk"):
    report_data = input_df.copy()

    num_cols = ["age", "height", "weight", "ap_hi", "ap_lo"]
    input_df[num_cols] = scaler.transform(input_df[num_cols])

    prob = model.predict_proba(input_df)[0][1] * 100
    level, remark = explain_risk(prob)
    advice = lifestyle_advice(report_data.iloc[0], bmi)

    st.session_state.history.append({
        "Date": datetime.now().strftime("%d-%m-%Y %H:%M"),
        "Risk %": round(prob,2),
        "Level": level
    })

    st.session_state.pdf = generate_pdf(
        report_data.iloc[0].to_dict(), prob, level, advice, remark
    )

    tab1, tab2, tab4, tab5 = st.tabs(
        ["📊 Risk Graph", "🧠 AI Analysis", "💾 History", "📄 Report"]
    )

    with tab1:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=prob,
            number={'suffix': "%"},
            gauge={'axis': {'range': [0,100]}}
        ))
        st.plotly_chart(fig, use_container_width=True)
        st.subheader(level)

    with tab2:
        for t in advice:
            st.success(t)

    with tab4:
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)

    with tab5:
        st.download_button(
            "⬇️ Download Health Report (PDF)",
            st.session_state.pdf,
            "cardio_health_report.pdf",
            "application/pdf"
        )
