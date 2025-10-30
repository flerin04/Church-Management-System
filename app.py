import streamlit as st
import pandas as pd
import mysql.connector
import datetime
from datetime import date, time, datetime

import warnings
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")


def get_connection():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Flerin@2004",
        database="church_db"
    )
    return conn

def create_table():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            phone VARCHAR(20),
            family_name VARCHAR(100)
        )
    ''')
    conn.commit()
    conn.close()

create_table()


def clear_inputs():
    st.session_state["name"] = ""
    st.session_state["phone"] = ""
    st.session_state["family_name"] = ""

def add_member_callback():
    nm = st.session_state["name"].strip()
    ph = st.session_state["phone"]
    fam = st.session_state["family_name"]

    if nm == "":
        st.warning("Please enter a name before adding.")
        return

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO members (name, phone, family_name) VALUES (%s, %s, %s)",
        (nm, ph, fam)
    )
    conn.commit()
    conn.close()

    st.success(f"✅ Member '{nm}' added!")
    clear_inputs()

st.title("Sacred Heart ✝️")
menu = ["Dashboard", "Members", "Events", "Donations"]
choice = st.sidebar.selectbox("Menu", menu)

if choice == "Dashboard":
    st.subheader("⛪ Church Overview")
    st.write("""
    
        St. Thomas Church, Karikkottakary, is a Syro-Malabar Catholic parish in Kannur, Kerala. 
        Founded in the early 20th century, it has grown into a strong faith community rooted in love, 
        service, and tradition. This system helps us manage members, events, and donations efficiently, 
        strengthening our mission to serve God and people.

        **Mission:** To serve with love and unity.  
        **Vision:** Faith in action, love in service.
    """)
    st.success("✨ Use the sidebar to manage Members, Events, and Donations.")

if choice == "Members":
    st.subheader("👥 Member Management")

    # Initialize defaults if missing
    for k in ("name", "phone", "family_name"):
        if k not in st.session_state:
            st.session_state[k] = ""

    # Inputs
    st.text_input("Full Name", key="name")
    st.text_input("Phone Number", key="phone")
    st.text_input("Family Name", key="family_name")

    # Buttons
    c1, c2 = st.columns(2)
    with c1:
        st.button("➕ Add Member", on_click=add_member_callback)
    with c2:
        st.button("🧹 Clear Fields", on_click=clear_inputs)

    # Show members
    st.write("### 📋 Current Members")
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM members", conn)
    conn.close()

    if df.empty:
        st.info("No members yet.")
    else:
        for _, row in df.iterrows():
            cols = st.columns([3, 3, 3, 1])
            cols[0].write(row["name"])
            cols[1].write(row["phone"])
            cols[2].write(row["family_name"])
            # ✅ Use %s for MySQL
            if cols[3].button("🗑️ Delete", key=f"del_{row['id']}"):
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("DELETE FROM members WHERE id = %s", (row["id"],))
                conn.commit()
                conn.close()
                st.warning(f"🗑️ Member '{row['name']}' deleted.")
                st.rerun()

elif choice == "Events":
    st.subheader("📅 Event Management")

    # --- Initialize session state for inputs ---
    for key, default in {
        "event_name": "",
        "event_date": date.today(),
        "event_hour": 10,
        "event_minute": "00",
        "am_pm": "AM"
    }.items():
        if key not in st.session_state:
            st.session_state[key] = default

    # --- Create Events Table if not exists ---
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INT AUTO_INCREMENT PRIMARY KEY,
            event_name VARCHAR(100) NOT NULL,
            event_date DATE NOT NULL,
            event_time VARCHAR(10) NOT NULL
        )
    """)
    conn.commit()
    conn.close()

    # --- Input Fields ---
    st.text_input("Event Name", key="event_name")
    st.date_input("Event Date", key="event_date")

    # --- Time Inputs: Hour, Minute (00–55, 5-min steps), AM/PM ---
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        st.selectbox("Hour", list(range(1, 13)), key="event_hour")
    with col2:
        minute_options = [f"{i:02d}" for i in range(0, 60, 5)]  # "00", "05", "10", ...
        st.selectbox("Minute", minute_options, key="event_minute")
    with col3:
        st.selectbox("AM/PM", ["AM", "PM"], key="am_pm")

    # --- Add Event ---
    if st.button("➕ Add Event"):
        if st.session_state.event_name.strip() == "":
            st.warning("Please enter an event name.")
        else:
            event_time_str = f"{st.session_state.event_hour:02d}:{st.session_state.event_minute} {st.session_state.am_pm}"
            conn = get_connection()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO events (event_name, event_date, event_time) VALUES (%s, %s, %s)",
                (st.session_state.event_name, st.session_state.event_date, event_time_str)
            )
            conn.commit()
            conn.close()
            st.success(f"✅ Event '{st.session_state.event_name}' added successfully!")

            # Reset fields safely
            for key in ["event_name", "event_date", "event_hour", "event_minute", "am_pm"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()

    # --- Clear Fields Button ---
    if st.button("🧹 Clear Fields"):
        for key in ["event_name", "event_date", "event_hour", "event_minute", "am_pm"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

    # --- Display All Events ---
    st.write("### 📋 Upcoming Events")
    conn = get_connection()
    df_events = pd.read_sql("SELECT * FROM events ORDER BY event_date ASC", conn)
    conn.close()

    if df_events.empty:
        st.info("No events added yet.")
    else:
        today = date.today()
        for _, row in df_events.iterrows():
            event_dt = row["event_date"]
            try:
                days_left = (event_dt - today).days
            except:
                days_left = None

            # Format event_time
            try:
                time_obj = datetime.strptime(row["event_time"], "%I:%M %p")
                formatted_time = time_obj.strftime("%I:%M %p")
            except:
                formatted_time = str(row["event_time"])

            is_past = days_left is not None and days_left < 0
            style = "color:gray; font-style:italic;" if is_past else "color:black;"

            cols = st.columns([3, 2, 2, 2, 1])
            cols[0].markdown(f"<p style='{style}'><b>{row['event_name']}</b></p>", unsafe_allow_html=True)
            cols[1].markdown(f"<p style='{style}'>{row['event_date']}</p>", unsafe_allow_html=True)
            cols[2].markdown(f"<p style='{style}'>{formatted_time}</p>", unsafe_allow_html=True)

            if days_left is not None:
                if days_left > 0:
                    cols[3].markdown(f"<p style='{style}'>🕒 {days_left} days left</p>", unsafe_allow_html=True)
                elif days_left == 0:
                    cols[3].markdown(f"<p style='color:green;'><b>🎉 Today!</b></p>", unsafe_allow_html=True)
                else:
                    cols[3].markdown(f"<p style='{style}'>📅 Past Event</p>", unsafe_allow_html=True)

            if cols[4].button("🗑️", key=f"del_event_{row['id']}"):
                conn = get_connection()
                cur = conn.cursor()
                cur.execute("DELETE FROM events WHERE id = %s", (row["id"],))
                conn.commit()
                conn.close()
                st.warning(f"🗑️ Event '{row['event_name']}' deleted.")
                st.rerun()

elif choice == "Donations":
    st.subheader("💰 Donation Management")

    # --- Initialize session_state ---
    if "recipient_name" not in st.session_state:
        st.session_state.recipient_name = ""
    if "amount" not in st.session_state:
        st.session_state.amount = ""
    if "purpose" not in st.session_state:
        st.session_state.purpose = ""
    if "date" not in st.session_state:
        st.session_state.date = date.today()
    if "reset_fields" not in st.session_state:
        st.session_state.reset_fields = False

    # --- Reset fields if flag is True ---
    if st.session_state.reset_fields:
        st.session_state.recipient_name = ""
        st.session_state.amount = ""
        st.session_state.purpose = ""
        st.session_state.date = date.today()
        st.session_state.reset_fields = False

    # --- Input Fields (no value= to avoid conflict) ---
    recipient_name = st.text_input("Recipient Name", key="recipient_name")
    date_input_value = st.date_input("Date", key="date")
    amount_str = st.text_input("Amount (₹)", key="amount")
    purpose = st.text_input("Purpose", key="purpose")



    # --- Database Connection ---
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INT AUTO_INCREMENT PRIMARY KEY,
            recipient_name VARCHAR(100),
            date DATE,
            amount DECIMAL(10,2),
            purpose VARCHAR(200)
        )
    """)
    conn.commit()

    # --- Add Donation ---


    if st.button("➕ Add Donation"):
        try:
            amount_val = float(amount_str)
        except ValueError:
            st.warning("Please enter a valid number for amount.")
            st.stop()

        if recipient_name.strip() == "" or amount_val <= 0:
            st.warning("Please enter recipient name and valid amount.")
        else:
            cur.execute(
                "INSERT INTO donations (recipient_name, date, amount, purpose) VALUES (%s, %s, %s, %s)",
                (recipient_name, date_input_value, amount_val, purpose)
            )
            conn.commit()
            st.success(f"✅ Donation of ₹{amount_val:,.2f} added for {recipient_name}!")

            # Set flag to reset fields safely
            st.session_state.reset_fields = True
            st.rerun()
        # --- Clear Fields Button ---

    if st.button("🧹 Clear Fields"):
        st.session_state.reset_fields = True
        st.rerun()

    # --- Fetch Donations ---
    df_donations = pd.read_sql("SELECT * FROM donations ORDER BY date DESC", conn)

    if df_donations.empty:
        st.info("No donations recorded yet.")
    else:
        st.write("### 📋 All Donations")

        # --- Display Donations with Delete Button ---
        for idx, row in df_donations.iterrows():
            cols = st.columns([2, 2, 1, 2, 1])
            cols[0].write(row["recipient_name"])
            cols[1].write(row["date"])
            cols[2].write(f"₹{row['amount']:,.2f}")
            cols[3].write(row["purpose"])
            delete_button = cols[4].button("❌ Delete", key=f"delete_{row['id']}")
            if delete_button:
                cur.execute("DELETE FROM donations WHERE id=%s", (row["id"],))
                conn.commit()
                st.success(f"Deleted donation for {row['recipient_name']}")
                st.rerun()

        # --- YEAR & MONTH SUMMARY ---
        df_donations["year"] = pd.to_datetime(df_donations["date"]).dt.year
        df_donations["month"] = pd.to_datetime(df_donations["date"]).dt.strftime("%B")

        years = sorted(df_donations["year"].unique(), reverse=True)
        selected_year = st.selectbox("Select Year to View Summary", years)

        df_year = df_donations[df_donations["year"] == selected_year]

        total_amount = df_year["amount"].sum()
        st.markdown(f"### 💵 Total Donations in {selected_year}: **₹{total_amount:,.2f}**")

        monthly_summary = (
            df_year.groupby("month")["amount"].sum()
            .reset_index()
            .sort_values(by="month", key=lambda x: pd.to_datetime(x, format="%B"))
        )

        st.write("#### 📆 Month-wise Donations")
        st.dataframe(monthly_summary)
        st.bar_chart(data=monthly_summary.set_index("month"))

    conn.close()
























