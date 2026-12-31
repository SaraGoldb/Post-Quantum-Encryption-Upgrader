"""The web page: browse files, upgrade them, and see each department's progress."""

# lets us read settings from outside the code
import os
# lets us wait a moment
import time
# lets us make dates easy to read
from datetime import datetime
# lets us use the time zone of whoever is looking at the page
from zoneinfo import ZoneInfo
# lets us round up
from math import ceil
# lets us point to a file, such as style.css
from pathlib import Path
# lets us call our API
import requests
# builds the web page
import streamlit as st
# our list of file types
from app.file_types import FILE_TYPES
# global variables
from app.settings import Encryption, PAGE_SIZE, RISKIEST_COUNT

# where our API is running; Docker sets its own address, otherwise use this PC
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# calls our API, or shows a friendly message and stops if something goes wrong
def call_api(method, path, params=None):
    try:
        # method is "GET" or "POST", and path is something like "/progress"
        answer = requests.request(method, f"{API_URL}{path}", params=params, timeout=30)
    # this happens when the API isn't running or takes too long
    except (requests.ConnectionError, requests.Timeout):
        st.error("The API isn't responding. Check that `fastapi dev app/api.py` is running, then refresh this page.")
        # stop here, so the rest of the page doesn't crash
        st.stop()

    # 500 and up means the API itself broke
    if answer.status_code >= 500:
        st.error("The API had a problem. Check the terminal where it's running.")
        st.stop()

    # give back the answer, so each tab can use it
    return answer

# turns "2033-06-05" into "Jun 5, 2033", and adds "at 08:02 PM" if there's a time
def pretty_time(text):
    # turn the text into a date
    when = datetime.fromisoformat(text)

    # if the date includes time, the timezone will need to be adjusted
    has_time = when.tzinfo is not None
    if has_time:
        # use the time zone of whoever is looking at the page
        when = when.astimezone(ZoneInfo(st.context.timezone))

    # when.day is 5, while %d would be 05
    day = f"{when:%b} {when.day}, {when:%Y}"
    return f"{day} at {when:%I:%M %p}" if has_time else day

# turns "credit_cards" into "Credit Cards", and short names like "ssn" into "SSN"
def pretty_name(name):
    return name.upper() if name in ["hr", "it", "cc", "ssn"] else name.replace("_", " ").title()

# puts a risk score in a colored badge
def score_badge(score):
    # the lowest score for each color, from riskiest to least risky
    risk_colors = {20: "red", 16: "orange", 0: "yellow"}

    # next gives the first color whose lowest score we reach
    color = next(color for lowest, color in risk_colors.items() if score >= lowest)
    return f":{color}-badge[{score}]"

# turns "ssn, govt_id" into one gray tag each
def risk_tags(text):
    return " ".join(f":gray-badge[{pretty_name(risk)}]" for risk in text.split(", "))

# draws one row in its own box, and returns the last column, so we can put a button there
def card_row(cells, widths, key):
    # the key gives the row a name, so style.css can find it
    with st.container(border=True, key=f"card_row_{key}"):
        cols = st.columns(widths, vertical_alignment="center")
        # put each cell in its column
        for column, cell in zip(cols, cells):
            column.write(cell)
    return cols[-1]

# draws a table from the API's rows, and returns the last column of every row
def card_table(rows, cols):
    # split the settings into a list of titles and a list of widths
    titles = [f"**{title}**" for title, width, style in cols.values()]
    widths = [width for title, width, style in cols.values()]

    # column names row
    card_row(titles, widths, key="titles")

    # data rows
    last_cols = []
    for i, row in enumerate(rows):
        # show each field its own way; skip columns that have no data, such as the button
        cells = [style(row[field]) for field, (title, width, style) in cols.items() if field in row]
        last_cols.append(card_row(cells, widths, key=i))
    return last_cols

# shows a card with one file's details
def show_file_card(file):
    # border=True draws a box around everything inside
    with st.container(border=True, key="file_card"):
        # the name on the left, and the encryption tag on the right
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.subheader(file["file_name"], width="content")
            # green if it's safe from quantum computers, red if it isn't
            if file["encryption_type"] == Encryption.MLKEM:
                st.badge("ML-KEM", icon="🔒", color="green", width="content")
            else:
                st.badge("RSA", icon="⚠️", color="red", width="content")

        # three facts with the same gap between them
        with st.container(horizontal=True, gap="large"):
            st.metric("ID", file["id"], width="content")
            # :, adds commas, such as 48,210
            st.metric("Customers", f"{file['customer_count']:,}", width="content")
            st.metric("Keep Secret Until", pretty_time(file["keep_until"]), width="content")

# shows an Upgrade button in the given spot; show_steps plays the upgrade steps
def show_upgrade_button(spot, file_id, key, show_steps=False):
    # stop here until someone clicks; each button needs its own key
    if not spot.button("Upgrade", key=key, width="stretch"):
        return None

    # the Upgrade tab's button only grays out, because the steps box shows progress
    waiting = "Upgrade" if show_steps else "⏳ Upgrading..."
    spot.button(waiting, disabled=True, width="stretch")
    
    # give people time to read it if steps aren't being shown
    if not show_steps:
        time.sleep(0.5)

    # ask our API to upgrade the file (POST, because it changes data)
    answer = call_api("POST", f"/files/{file_id}/upgrade")

    # play the steps before the button changes to Upgraded
    if show_steps and "old_key_size" in answer.json():
        show_upgrade_steps(answer.json())

    # the API only sends a time if the file was already upgraded before
    # .ok is True if it worked, and False for errors such as 404
    if not answer.ok:
        label = "❌ Not upgraded"
    elif "upgraded_at" in answer.json():
        label = "ℹ️ Already upgraded"
    else:
        label = "✅ Upgraded"

    spot.button(label, disabled=True, width="stretch")
    # give back the API's answer, so each tab can decide what to do next
    return answer

# shows each step of a finished upgrade, in a box that folds open and closed
def show_upgrade_steps(result):
    steps = [f"Opened the old RSA-{result['old_key_size']} lock", "Locked the same file key with ML-KEM",
             "Checked the new lock opens it", "Saved to the database"]
    # the same steps, each with a green check in front
    checks = [f":green[:material/check:] &ensp;{step}" for step in steps]
    # one spot for the whole box, so the finished box replaces the first one
    spot = st.empty()

    # spin each step, then check it off
    with spot.container(key="upgrading"):
        with st.expander("Upgrading...", expanded=True):
            for step, check in zip(steps, checks):
                line = st.empty()
                with line, st.spinner(step):
                    time.sleep(1.5)
                line.write(check)

    # draw the box again, with the message as its header
    with spot.container(key="upgraded"):
        with st.expander(f":green[{result['message']}]", expanded=True):
            for check in checks:
                st.write(check)

# asks the API for the page people clicked, and gives back its rows and the page key
def get_page(path, **filters):
    # each list, and each new filter, gets its own key, so it starts at page 1
    page_key = f"page_{path}_{filters}"
    # the page people clicked, or 1 at first
    page = st.session_state.get(page_key, 1)
    rows = call_api("GET", path, params={"page": page, **filters}).json()
    return rows, page_key

# shows page numbers, such as < 1 2 3 ... 52 >
def show_page_numbers(rows, key):
    # every row has the total; if there are no rows, show 1 page
    total = rows[0]["total"] if rows else 1
    # center the page numbers
    with st.container(horizontal=True, horizontal_alignment="center"):
        # round up, so 41 rows need 3 pages
        st.pagination(ceil(total / PAGE_SIZE), key=key)

# add our own styling to the page
st.html(Path("app/style.css"))

# make the page wide, and give the browser tab a name and icon
title = "QuantumSafe"
st.set_page_config(page_title=title, page_icon="🔐", layout="wide")

# the title in binary, repeated to fill wide screens; :08b turns each letter into 8 bits
binary = " ".join(f"{letter:08b}" for letter in (title * 10).encode())
# give it to style.css as --binary
st.html(f"<style>:root {{ --binary: '{binary}' }}</style>")

# the header: the title stays when you scroll, and the subtitle scrolls away
# each key gives that part a name, so style.css can find it
with st.container(key="header"):
    # anchor=False removes the link icon next to the title
    st.title(title, anchor=False)
with st.container(key="caption"):
    # caption is small, faded text
    st.caption("Moving a bank's files from RSA to quantum-safe ML-KEM")

# make one tab for each part of the page
files_tab, risky_tab, upgrade_tab, progress_tab, history_tab = st.tabs(
    ["All Files", "Riskiest Files", "Upgrade", "Progress", "History"],
    on_change="rerun",
)


# ALL FILES: one page at a time, with filters
if files_tab.open:
    with files_tab:
        # TITLE
        st.header("All Files")

        # FILTERS: two boxes side by side
        encryption_column, type_column = st.columns(2)
        # index=None means nothing is chosen at first, so we show every file
        encryption_type = encryption_column.selectbox("Encryption", list(Encryption), index=None, placeholder="All")
        file_type = type_column.selectbox("File Type", list(FILE_TYPES), index=None, placeholder="All")

        # ROW DATA & PAGE KEY
        rows, page_key = get_page("/files", encryption_type=encryption_type, file_type=file_type)

        # COLUMN CONFIGURATION
        # note: Streamlit puts numbers on the right unless you tell it not to
        date = "MMM D, YYYY"
        date_time = date + " [at] hh:mm A"
        cols = {
            "id": st.column_config.NumberColumn("ID", alignment="left"),
            "file_name": "File Name",
            "file_type": "File Type",
            "encryption_type": "Encryption",
            "key_size": st.column_config.NumberColumn("Key Size", format="%d bits", alignment="left"),
            "created_at": st.column_config.DatetimeColumn("Created", format=date_time, 
                                                          timezone=st.context.timezone),
            "keep_until": st.column_config.DateColumn("Keep Secret Until", format=date),
            "upgraded_at": st.column_config.DatetimeColumn("Upgraded", format=date_time, 
                                                           timezone=st.context.timezone, width="medium"),
        }

        # TABLE
        st.dataframe(rows, hide_index=True, height="content", placeholder="n/a",
                     column_config=cols, column_order=list(cols))

        # PAGE NUMBERS
        show_page_numbers(rows, page_key)

# RISKIEST FILES: each with an Upgrade button
if risky_tab.open:
    with risky_tab:
        # TITLE
        st.header(f'{RISKIEST_COUNT} Riskiest Files')

        # ROW DATA & PAGE KEY
        rows, page_key = get_page("/riskiest-files")

        # COLUMN CONFIGURATION: title, width compared to the others, how to style it
        cols = {
            "id": ("ID", 0.8, str),
            "file_name": ("File Name", 2.9, str),
            "risk_factors": ("Risk Factors", 3.7, risk_tags),
            "risk_score": ("Score", 0.9, score_badge),
            # .format puts the value in place of `{}` and `:,` adds commas such as 73,234
            "customer_count": ("Customers", 1.4, "{:,}".format),
            # the button's column; it has no data
            "action": ("Action", 1.5, None),
        }

        # TABLE: put an Upgrade button in the last column of each row
        for file, column in zip(rows, card_table(rows, cols)):
            # .empty() makes a spot for the button, which the function can change
            answer = show_upgrade_button(column.empty(), file["id"], key=file["id"])
            # None means nobody clicked
            if answer is not None:
                # let people see that it worked, then reload the list
                time.sleep(1)
                st.rerun()

        # PAGE NUMBERS
        show_page_numbers(rows, page_key)

# UPGRADE: any file by its id
if upgrade_tab.open:
    with upgrade_tab:
        # TITLE
        st.header("Upgrade File by ID")

        # ID BOX & UPGRADE BUTTON: side by side, lined up at the bottom
        id_column, button_column = st.columns([3, 1], vertical_alignment="bottom")
        file_id = id_column.number_input("File ID", min_value=1)
        # the steps get their own spot, so they don't cover the card
        with st.container():
            answer = show_upgrade_button(button_column.empty(), file_id, key="upgrade_by_id", show_steps=True)

        # MESSAGE after an upgrade attempt
        if answer is not None and answer.ok:
            result = answer.json()
            # a new upgrade already has its message on the steps box
            if "upgraded_at" in result:
                st.success(f"{result['message']} on {pretty_time(result['upgraded_at'])}")

        # DETAILS the file's card, or why there isn't one
        found = call_api("GET", f"/files/{file_id}")
        if found.ok:
            show_file_card(found.json())
        else:
            st.error(found.json()["detail"])

# PROGRESS: one bar for each department
if progress_tab.open:
    with progress_tab:
        # TITLE
        st.header("Upgrade Progress")

        # PROGRESS DATA
        departments = call_api("GET", "/progress").json()

        # PROGRESS BAR per department
        for department in departments:
            name = pretty_name(department["department"])
            percent = department["percent_upgraded"]
            # no gap, so the text sits close to its bar
            with st.container(gap=None):
                # name on the left, percent on the right
                name_column, percent_column = st.columns(2)
                # ##### is a small header
                # &ensp; is a spacer, to match the space after the percent
                name_column.write(f'##### &ensp;{name}')
                # markdown, because write can't align text to the right
                percent_column.markdown(f'##### {percent}%', text_alignment="right")
                # the bar goes from 0 to 1, so 19.3% is 0.193
                st.progress(percent / 100)

# HISTORY: the latest upgrades, newest first
if history_tab.open:
    with history_tab:
        # TITLE
        st.header("Upgrade History")

        # ROW DATA & PAGE KEY
        rows, page_key = get_page("/audit")

        # COLUMN CONFIGURATION: title, width compared to the others, how to style it
        cols = {
            "file_name": ("File Name", 3, str),
            "old_key_size": ("Upgrade", 3, ":red-badge[RSA-{}] → :green-badge[🔒 ML-KEM]".format),
            "upgraded_at": ("Date Upgraded", 2, pretty_time),
        }

        # TABLE
        card_table(rows, cols)

        # PAGE NUMBERS
        show_page_numbers(rows, page_key)


