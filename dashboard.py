"""The web page: browse files, upgrade them, and see each department's progress."""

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
from file_types import FILE_TYPES
# global variable
from settings import PAGE_SIZE

# where our API is running
API_URL = "http://127.0.0.1:8000"

# what to call each column, and how to show the dates
# note: Streamlit puts numbers on the right unless you tell it not to
FILE_COLUMNS = {
    "id": st.column_config.NumberColumn("ID", alignment="left"),
    "file_name": "File Name",
    "file_type": "File Type",
    "encryption_type": "Encryption",
    "key_size": st.column_config.NumberColumn("Key Size", format="%d bits", alignment="left"),
    "created_at": st.column_config.DatetimeColumn("Created", format="MMM D, YYYY [at] hh:mm A",
                                                  timezone=st.context.timezone),
    "keep_until": st.column_config.DateColumn("Keep Secret Until", format="MMM D, YYYY"),
    "upgraded_at": st.column_config.DatetimeColumn("Upgraded", format="MMM D, YYYY [at] hh:mm A",
                                                   timezone=st.context.timezone, width=150),
}

# calls our API, or shows a friendly message and stops if something goes wrong
def call_api(method, path, params=None):
    try:
        # method is "GET" or "POST", and path is something like "/progress"
        answer = requests.request(method, f"{API_URL}{path}", params=params)
    # this happens when the API isn't running
    except requests.ConnectionError:
        st.error("The API is off. Start it with `fastapi dev api.py`, then refresh this page.")
        # stop here, so the rest of the page doesn't crash
        st.stop()

    # 500 and up means the API itself broke
    if answer.status_code >= 500:
        st.error("The API had a problem. Check the terminal where it's running.")
        st.stop()

    # give back the answer, so each tab can use it
    return answer

# turns a time from the API into something like "Dec 5, 2026 at 08:02 PM"
def pretty_time(text):
    # turn the text into a date, in the time zone of whoever is looking at the page
    when = datetime.fromisoformat(text).astimezone(ZoneInfo(st.context.timezone))
    # when.day is 5, while %d would be 05
    return f"{when:%b} {when.day}, {when:%Y at %I:%M %p}"

# shows an Upgrade button in the given spot, and upgrades the file when it's clicked
def show_upgrade_button(spot, file_id, key):
    # stop here until someone clicks; each button needs its own key
    if not spot.button("Upgrade", key=key, width="stretch"):
        return None

    # each message is a button that can't be clicked, so the box stays the same size
    spot.button("⏳ Upgrading...", disabled=True, width="stretch")
    # give people time to read it
    time.sleep(0.5)

    # ask our API to upgrade the file (POST, because it changes data)
    answer = call_api("POST", f"/files/{file_id}/upgrade")
    # .ok is True if it worked, and False for errors such as 404
    label = "✅ Upgraded" if answer.ok else "❌ Not upgraded"
    spot.button(label, disabled=True, width="stretch")
    # give back the API's answer, so each tab can decide what to do next
    return answer

# shows a card with one file's details
def show_file_card(file):
    # border=True draws a box around everything inside
    with st.container(border=True, key="file_card"):
        # the name on the left, and the encryption tag on the right
        with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
            st.subheader(file["file_name"], width="content")
            # green if it's safe from quantum computers, red if it isn't
            if file["encryption_type"] == "ML-KEM":
                st.badge("ML-KEM", icon="🔒", color="green", width="content")
            else:
                st.badge("RSA", icon="⚠️", color="red", width="content")

        # three facts with the same gap between them
        with st.container(horizontal=True, gap="large"):
            st.metric("ID", file["id"], width="content")
            # :, adds commas, such as 48,210
            st.metric("Customers", f"{file['customer_count']:,}", width="content")
            st.metric("Keep Secret Until", pretty_time(file["keep_until"]), width="content")


# shows page numbers, such as < 1 2 3 ... 52 >
def show_page_numbers(rows, key):
    # every row has the total; if there are no rows, show 1 page
    total = rows[0]["total"] if rows else 1
    # center the page numbers
    with st.container(horizontal=True, horizontal_alignment="center"):
        # round up, so 41 rows need 3 pages
        st.pagination(ceil(total / PAGE_SIZE), key=key)
    
# add our own styling to the page
st.html(Path("style.css"))

# the big title at the top
st.title("Post-Quantum Encryption Upgrader")

# make one tab for each part of the page
files_tab, risky_tab, upgrade_tab, progress_tab, history_tab = st.tabs(
    ["All Files", "Riskiest Files", "Upgrade", "Progress", "History"],
    on_change="rerun",
)

# upgrade any file by its id
if upgrade_tab.open:
    with upgrade_tab:
        # title of this tab
        st.header("Upgrade File by ID")

        # put the id box and the button side by side, lined up at the bottom
        id_column, button_column = st.columns([3, 1], vertical_alignment="bottom")
        file_id = id_column.number_input("File ID", min_value=1)
        answer = show_upgrade_button(button_column.empty(), file_id, key="upgrade_by_id")

        # after an upgrade, show the API's message
        if answer is not None and answer.ok:
            result = answer.json()
            message = result["message"]
            # the API only sends a time if the file was already upgraded before
            if "upgraded_at" in result:
                message += f' on {pretty_time(result['upgraded_at'])}'
            st.success(message)

        # get the file's newest details, or explain that it doesn't exist
        found = call_api("GET", f"/files/{file_id}")
        if found.ok:
            show_file_card(found.json())
        else:
            st.error(found.json()["detail"])


# every file, 20 at a time, with filters
if files_tab.open:
    with files_tab:
        # title of this tab
        st.header("All Files")

        # put the two boxes side by side
        encryption_column, type_column = st.columns(2)
        # index=None means nothing is chosen at first, so we show every file
        encryption_type = encryption_column.selectbox("Encryption", ["RSA", "ML-KEM"], index=None, placeholder="All")
        file_type = type_column.selectbox("File Type", list(FILE_TYPES), index=None, placeholder="All")

        # the filters are part of the key, so a new filter starts back at page 1
        page_key = f"files_page_{encryption_type}_{file_type}"
        page = st.session_state.get(page_key, 1)

        # ask our API for this page; requests leaves out anything that is None
        all_files = call_api("GET", "/files", params={
            "page": page,
            "encryption_type": encryption_type,
            "file_type": file_type,
        }).json()

        # show the files as a table
        st.dataframe(all_files, hide_index=True, height="content", placeholder="n/a",
                     column_config=FILE_COLUMNS, column_order=list(FILE_COLUMNS))
        
        show_page_numbers(all_files, page_key)


# the riskiest files, each with an Upgrade button
if risky_tab.open:
    with risky_tab:
        # let people choose how many files to see, starting with 5
        limit = st.number_input("How many files would you like to view?", min_value=1, max_value=100, value=5)

        # title of this tab
        st.header(f"{limit} Riskiest Files")
        
        # ask our API for the chosen number of riskiest files
        files = call_api("GET", "/riskiest-files", params={"limit": limit}).json()

        # names of the columns
        col_div = [1, 2, 1, 1]
        id_column, name_column, score_column, button_column = st.columns(col_div)
        id_column.write("**File ID**")
        name_column.write("**File Name**")
        score_column.write("**Risk**")
        button_column.write(" ")
        
        # show one row for each file
        for file in files:
            # split the row into 4 columns; the second is 2 times wider
            id_column, name_column, score_column, button_column = st.columns(col_div, vertical_alignment="center")
            id_column.write(f'{file["id"]}')
            name_column.write(file["file_name"])
            score_column.write(f'{file["risk_score"]}')

            # a spot for the button, which the function can change
            button_spot = button_column.empty()
            answer = show_upgrade_button(button_spot, file["id"], key=file["id"])
            # None means nobody clicked
            if answer is not None:
                # let people see that it worked, then reload the list
                time.sleep(1)
                st.rerun()


# one bar for each department
if progress_tab.open:
    with progress_tab:
        # title of this tab
        st.header("Upgrade Progress")

        # ask our API for each department's progress
        departments = call_api("GET", "/progress").json()

        # show one progress bar for each department
        for department in departments:
            name = department["department"]
            # "credit_cards" becomes "Credit Cards", and 2-letter names like "hr" become "HR"
            pretty_name = name.upper() if len(name) == 2 else name.replace("_", " ").title()
            percent = department["percent_upgraded"]
            # no gap, so the text sits close to its bar
            with st.container(gap=None):
                # name on the left, percent on the right
                name_column, percent_column = st.columns(2)
                # ##### is a small header
                # &ensp; is a spacer, to match the space after the percent
                name_column.write(f'##### &ensp;{pretty_name}')
                # markdown, because write can't align text to the right
                percent_column.markdown(f'##### {percent}%', text_alignment="right")
                # the bar goes from 0 to 1, so 19.3% is 0.193
                st.progress(percent / 100)


# the latest upgrades, newest first
if history_tab.open:
    with history_tab:
        # the page people clicked, or 1 at first
        page = st.session_state.get("history_page", 1)
        upgrades = call_api("GET", "/audit", params={"page": page}).json()

        # title of this tab
        st.header(f'Upgrade History')

        # names of the columns
        col_div = [5, 4, 3]
        name_column, change_column, time_column = st.columns(col_div)
        name_column.write("**File Name**")
        change_column.write("**Upgrade**")
        time_column.write("**Date Upgraded**")
        
        # show one row for each upgrade
        for upgrade in upgrades:
            name_column, change_column, time_column = st.columns(col_div, vertical_alignment="center")
            name_column.write(upgrade["file_name"])
            # a red tag, an arrow, and a green tag
            change_column.markdown(f":red-badge[RSA-{upgrade["old_key_size"]}] → :green-badge[🔒 ML-KEM]")
            time_column.caption(pretty_time(upgrade["upgraded_at"]))

        show_page_numbers(upgrades, "history_page")


