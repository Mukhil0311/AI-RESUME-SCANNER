import os
import json
import streamlit as st
import PyPDF2
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="AI Resume Scanner",
    page_icon="📄",
    layout="wide"
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def ask_ai(prompt):
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content

def extract_pdf(file):
    reader = PyPDF2.PdfReader(file)
    return "".join(page.extract_text() or "" for page in reader.pages)

st.title("📄 AI Resume Scanner")
st.caption("Upload your resume and get ATS score, strengths, weaknesses, keywords, and tips")

left, right = st.columns([1, 1])

with left:
    st.subheader("Upload Resume")

    resume_file = st.file_uploader("PDF resume", type=["pdf"])

    job_role = st.text_input(
        "Target job role:",
        placeholder="e.g. Data Scientist"
    )

    job_desc = st.text_area(
        "Paste Job Description (optional):",
        height=130
    )

    scan_btn = st.button("Scan Resume", use_container_width=True)

with right:
    st.subheader("Resume Analysis Result")

    if scan_btn:
        if not resume_file:
            st.error("Please upload a PDF resume!")

        elif not job_role:
            st.error("Please enter target job role!")

        else:
            with st.spinner("Scanning resume..."):
                resume_text = extract_pdf(resume_file)

                prompt = (
                    "You are an ATS and HR expert.\n"
                    "Analyze the resume for this role: " + job_role + "\n\n"
                    "Job description:\n" + job_desc + "\n\n"
                    "Resume text:\n" + resume_text[:3000] + "\n\n"
                    "Return ONLY valid JSON with these keys:\n"
                    "ats_score as number from 0 to 100,\n"
                    "overall_rating as text,\n"
                    "strengths as list of 3 items,\n"
                    "weaknesses as list of 3 items,\n"
                    "missing_keywords as list of 5 items,\n"
                    "improvement_tips as list of 3 items,\n"
                    "summary as 2 sentences."
                )

                raw = ask_ai(prompt).strip()

                if "```" in raw:
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:].strip()

                try:
                    result = json.loads(raw)

                    score = result["ats_score"]

                    if score >= 75:
                        color = "green"
                    elif score >= 50:
                        color = "orange"
                    else:
                        color = "red"

                    st.markdown(
                        "<div style='text-align:center;padding:20px;"
                        "background:#1a1a2e;border-radius:12px;"
                        "border:2px solid " + color + "'>"
                        "<h1 style='color:" + color + ";font-size:64px'>"
                        + str(score) +
                        "</h1>"
                        "<p style='color:white;'>ATS Score / 100</p>"
                        "<p style='color:white;'>" + result["overall_rating"] + "</p>"
                        "</div>",
                        unsafe_allow_html=True
                    )

                    st.info(result["summary"])

                    c1, c2 = st.columns(2)

                    with c1:
                        st.success("Strengths")
                        for s in result["strengths"]:
                            st.write("- " + s)

                        st.error("Weaknesses")
                        for w in result["weaknesses"]:
                            st.write("- " + w)

                    with c2:
                        st.warning("Missing Keywords")
                        for k in result["missing_keywords"]:
                            st.write("- " + k)

                        st.info("Improvement Tips")
                        for t in result["improvement_tips"]:
                            st.write("- " + t)

                except Exception:
                    st.error("AI response could not be parsed as JSON.")
                    st.write(raw)