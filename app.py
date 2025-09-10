# Radian Marketing Cold Email Automation
# This script automates the process of generating and sending personalized cold emails

import streamlit as st
import pandas as pd
import time
import openai
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
import email_validator
import os
import requests
from bs4 import BeautifulSoup

# ----------------------------
# 🔑 YOUR API KEYS
# ----------------------------
# For local development, load .env (optional, not needed on Streamlit Cloud)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import streamlit as st
import os

def get_secret(key):
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key)

OPENAI_API_KEY = get_secret("OPENAI_API_KEY")
BREVO_API_KEY = get_secret("BREVO_API_KEY")
SENDER_NAME = get_secret("SENDER_NAME")
SENDER_EMAIL = get_secret("SENDER_EMAIL")

openai.api_key = OPENAI_API_KEY

config = sib_api_v3_sdk.Configuration()
config.api_key['api-key'] = BREVO_API_KEY
email_api = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(config))



# ----------------------------
# 🔍 Brevo Preflight Check
# ----------------------------
BREVO_READY = False
BREVO_ERROR = ""
try:
    if BREVO_API_KEY:
        account_api = sib_api_v3_sdk.AccountApi(sib_api_v3_sdk.ApiClient(config))
        _ = account_api.get_account()
        BREVO_READY = True
    else:
        BREVO_ERROR = "Missing BREVO_API_KEY"
except ApiException as e:
    BREVO_READY = False
    BREVO_ERROR = str(e)

# ----------------------------
# 📬 Email Validation
# ----------------------------
def is_valid_email_address(email):
    try:
        if isinstance(email, bytes):
            email = email.decode("utf-8")
        email_validator.validate_email(email)
        return True
    except email_validator.EmailNotValidError:
        return False

def is_role_based_email(email):
    role_keywords = ["info", "support", "admin", "contact", "sales", "team", "hello"]
    local_part = email.split("@")[0].lower()
    return any(local_part.startswith(role) for role in role_keywords)

# ----------------------------
# 🌐 Website Scraping for Personalization
# ----------------------------
def scrape_website_info(website_url):
    """Scrape website title and meta description for personalization."""
    try:
        resp = requests.get(website_url, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        meta_desc = ""
        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag and desc_tag.get("content"):
            meta_desc = desc_tag["content"].strip()
        return title, meta_desc
    except Exception as e:
        return "", ""

# ----------------------------
# ✍️ Email Generation
# ----------------------------
def generate_email(company, website, keywords, first_name):
    # Now this works!
    title, meta_desc = scrape_website_info(website)
    website_info = f"Website Title: {title}\nMeta Description: {meta_desc}" if (title or meta_desc) else "No website info found."

    prompt = f"""
- Subject: Write a short, highly personalized, TL;DR-style cold email for ecommerce brands and online store owners. The tone must be handcrafted, warm, and results-focused while positioning Radian Marketing as the partner for Ecommerce Social Selling.

- Context:
- Radian Marketing now focuses exclusively on one service: Ecommerce Social Selling — turning Instagram, Facebook, and TikTok into repeatable sales engines (awareness → engagement → conversions).
- Offer/Lead Magnet: Create the prospect’s first Instagram grid (9 posts) OR a short AI-powered product/store video — completely free, no strings attached.
- Target Audience: Ecommerce brands and online store owners.

- Your task: Generate an ultra-personalized cold email on behalf of Radian Marketing that opens with a TL;DR, greets the recipient by first name if provided (First Name: {first_name}), references their brand/site if available, highlights a realistic social-selling challenge, and invites them to claim the free grid or AI video.

- Email Purpose: Build trust fast, demonstrate value upfront (reciprocity), and prompt a low-friction next step (send brief form to start the free deliverable).

- Follow this structure for the email body:
- 1) Greeting + First name if available (use "{first_name}" if present).
- 2) TL;DR line offering: “we’ll create your first Instagram grid (9 posts) or an AI-powered product video — free.”
- 3) One-sentence positioning: Ecommerce Social Selling that drives sales, not just likes; we turn IG/FB/TikTok into a repeatable sales engine.
- 4) Personal appreciation hook referencing their brand/site/category using details derived from Website Info or Keywords. Be concrete (e.g., tone, product line, positioning), avoid generic compliments.
- 5) Call out a realistic challenge: inconsistent sales from social, low engagement to conversion, content without a funnel, rising CAC from ads, etc.
- 6) Light proof/process: what they’ll get in the free sample (scroll‑stopping grid OR high‑impact AI video) and how it sets tone for ongoing social selling.
- 7) Soft CTA: ask permission to send a quick brief form to start the free grid/video.
- 8) Sign-off with “Looking forward,” + Bhaskar Gupta, Founder, Radian Marketing (you may include the website as text: radianmarketing.com if natural).

- Formatting & Rules:
- Subject line + email body only.
- Write in short lines (max 1–2 sentences per paragraph), max 7 total sentences.
- Human, clear, and non-hypey. No emojis, no ALL CAPS.
- Keep it TL;DR first; the offer must be crystal clear.
- Include exactly one specific reference sourced from Website Info or Keywords so it does not read like a template. Avoid generic phrases like "great website" or "impressive brand" without specifics.

- Personalization Inputs:
Company: {company}
Website: {website}
Keywords: {keywords}
Website Info (scraped): {website_info}

Email Format:
Subject: <short subject>
Body:
- TL;DR line with the free grid/video offer
- 1–2 lines: positioning + appreciation + challenge
- 1–2 lines: what the free sample includes and why it matters
- Soft CTA to send the brief form
- Sign-off ("Looking forward,\nBhaskar Gupta\nFounder, Radian Marketing")
"""

    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=700,
    )
    result = response.choices[0].message.content.strip()

    # Extract subject and body, ensuring subject is not duplicated in the body
    subject = ""
    body = ""
    lines = result.splitlines()
    found_subject = False
    found_body = False
    body_lines = []

    for line in lines:
        if not found_subject and line.lower().startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
            found_subject = True
        elif line.lower().startswith("body:"):
            found_body = True
            continue  # skip the "Body:" line itself
        elif found_body:
            body_lines.append(line)

    # If subject/body not found, fallback to defaults
    if not subject:
        subject = "We’ll design your first IG grid (9 posts) free"
    if not body_lines:
        # fallback: use everything except subject line
        body_lines = [l for l in lines if not l.lower().startswith("subject:") and not l.lower().startswith("body:")]

    body = "\n".join(body_lines).strip()

    # Remove subject line if it accidentally appears at the top of the body
    if body.lower().startswith(subject.lower()):
        body = body[len(subject):].lstrip(" :\n")

    if "stop" not in body.lower():
        body += "\n\nIf this isn't for you, just reply STOP."

    return subject, body

    if "stop" not in body.lower():
        body += "\n\nIf this isn't for you, just reply STOP."

    return subject, body

def generate_followup_email(company, website, keywords, prev_subject, prev_body, first_name):
    # Scrape website info for personalization
    title, meta_desc = scrape_website_info(website)
    website_info = f"Website Title: {title}\nMeta Description: {meta_desc}" if (title or meta_desc) else "No website info found."

    prompt = f"""
- Subject: Write a short, warm, TL;DR-style follow-up for an ecommerce brand/online store owner about our Ecommerce Social Selling offer. Reference the previous email subject: "{prev_subject}".
- Keep it friendly, value-first, and non-pushy. Offer a concrete next step to claim the free deliverable.
 - Greet them by first name if provided (First Name: {first_name}).

Company: {company}
Website: {website}
Keywords: {keywords}
Website Info (scraped): {website_info}
Previous Email Body: {prev_body}

Guidelines:
- 1) Open with a brief callback to the earlier note and restate the TL;DR offer (free first Instagram grid or AI-powered product video).
- 2) Add one new observation or idea based on their site/category (draw from Website Info or Keywords) to demonstrate thoughtfulness. Be specific, not generic.
- 3) Soft CTA: ask if you can send the quick brief form to get started on the free grid/video.
- 4) Sign off with “Looking forward,” + Bhaskar Gupta.

Email Format:
Subject: <short subject>
Body:
- Callback + TL;DR restatement of the free offer
- 1 new idea/insight tied to their brand/site
- Soft CTA to send the brief form
- Sign-off ("Looking forward,\nBhaskar Gupta")
"""

    client = openai.OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=700,
    )
    result = response.choices[0].message.content.strip()

    # Extract subject and body
    subject = ""
    body = ""
    lines = result.splitlines()
    found_subject = False
    found_body = False
    body_lines = []

    for line in lines:
        if not found_subject and line.lower().startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
            found_subject = True
        elif line.lower().startswith("body:"):
            found_body = True
            continue
        elif found_body:
            body_lines.append(line)

    if not subject:
        subject = "Quick follow-up: free IG grid or AI product video"
    if not body_lines:
        body_lines = [l for l in lines if not l.lower().startswith("subject:") and not l.lower().startswith("body:")]

    body = "\n".join(body_lines).strip()

    if body.lower().startswith(subject.lower()):
        body = body[len(subject):].lstrip(" :\n")

    if "stop" not in body.lower():
        body += "\n\nIf this isn't for you, just reply STOP."

    return subject, body

# ----------------------------
# 📤 Send Email
# ----------------------------
def send_email(to_email, to_name, subject, body):
    email_data = sib_api_v3_sdk.SendSmtpEmail(
        to=[{"email": to_email, "name": to_name}],
        sender={"email": SENDER_EMAIL, "name": SENDER_NAME},
        subject=subject,
        html_content=body.replace("\n", "<br>")
    )
    return email_api.send_transac_email(email_data)

# ----------------------------
# 🖥️ Streamlit UI
# ----------------------------
st.set_page_config(page_title="Radian Marketing Outreach", layout="wide")
st.title("📬 Radian Marketing: Cold Email Automation")
st.markdown("Upload your lead CSV and let AI generate and send personalized cold emails.")

with st.sidebar:
    st.subheader("Delivery Status")
    if BREVO_READY:
        st.success("Brevo connected")
    else:
        st.error("Brevo not ready: " + (BREVO_ERROR or "Unknown error"))
        st.markdown("- Ensure your API key is active and has v3 access.\n- In Brevo, create a new API key under SMTP & API.\n- Verify your sender (`SENDER_EMAIL`) is validated in Brevo.\n- If you just created the key, wait a minute and retry.")

file = st.file_uploader("📁 Upload CSV (with columns: co_name, website, email, keywords, First Name or Name)", type="csv")

if file:
    df = pd.read_csv(file)
    st.success(f"Loaded {len(df)} leads from file.")

    start = st.number_input("Start index", 0, len(df)-1, value=0)
    end = st.number_input("End index", start+1, len(df), value=min(len(df), start+10))

    if st.button("🚀 Start Sending Emails"):
        if not BREVO_READY:
            st.error("Cannot send: Brevo API key not enabled/authorized. See sidebar for steps.")
            st.stop()
        skipped = []
        for i in range(start, end):
            row = df.iloc[i]
            company = str(row.get("co_name", "")).strip()
            website = str(row.get("website", "")).strip()
            email = str(row.get("email", "")).strip()
            keywords = str(row.get("keywords", "")).strip()
            first_name = str(row.get("First Name", "")).strip() or str(row.get("Name", "")).strip() or company

            # Only skip if email is missing or invalid
            if not email or not is_valid_email_address(email):
                skipped.append((i, email, "Invalid email"))
                continue

            st.markdown(f"#### ✉️ Sending to {first_name} ({email})")

            try:
                subject, body = generate_email(company, website, keywords, first_name)
                st.code(f"Subject: {subject}", language="text")
                st.code(body, language="markdown")

                send_email(email, first_name, subject, body)
                st.success(f"✅ Sent to {email}")
            except ApiException as e:
                st.error(f"❌ Brevo API Error: {e}")
                skipped.append((i, email, "Brevo error"))
            except Exception as e:
                st.error(f"❌ AI/General Error: {e}")
                skipped.append((i, email, "General error"))

            time.sleep(1.5)  # avoid rate limits

        st.balloons()
        st.success("✅ All emails processed!")

        if skipped:
            st.warning(f"⚠️ Skipped {len(skipped)} emails.")
            st.dataframe(pd.DataFrame(skipped, columns=["Row", "Email", "Reason"]))
    if st.button("🔁 Send Follow-up Emails"):
        if not BREVO_READY:
            st.error("Cannot send: Brevo API key not enabled/authorized. See sidebar for steps.")
            st.stop()
        skipped = []
        for i in range(start, end):
            row = df.iloc[i]
            company = str(row.get("co_name", "")).strip()
            website = str(row.get("website", "")).strip()
            email = str(row.get("email", "")).strip()
            keywords = str(row.get("keywords", "")).strip()
            first_name = str(row.get("First Name", "")).strip() or str(row.get("Name", "")).strip() or company

            if not email or not is_valid_email_address(email):
                skipped.append((i, email, "Invalid email"))
                continue

            st.markdown(f"#### 🔁 Sending follow-up to {first_name} ({email})")

            try:
                # Generate the original email to use as context for the follow-up
                prev_subject, prev_body = generate_email(company, website, keywords, first_name)
                subject, body = generate_followup_email(company, website, keywords, prev_subject, prev_body, first_name)
                st.code(f"Subject: {subject}", language="text")
                st.code(body, language="markdown")

                send_email(email, first_name, subject, body)
                st.success(f"✅ Follow-up sent to {email}")
            except ApiException as e:
                st.error(f"❌ Brevo API Error: {e}")
                skipped.append((i, email, "Brevo error"))
            except Exception as e:
                st.error(f"❌ AI/General Error: {e}")
                skipped.append((i, email, "General error"))

            time.sleep(1.5)  # avoid rate limits

        st.balloons()
        st.success("✅ All follow-up emails processed!")

        if skipped:
            st.warning(f"⚠️ Skipped {len(skipped)} emails.")
            st.dataframe(pd.DataFrame(skipped, columns=["Row", "Email", "Reason"]))
else:
    st.info("Please upload a CSV to begin.")