"""The web page: browse files, upgrade them, and see each department's progress."""

# lets us wait a moment
import time
# lets us point to a file, such as style.css
from pathlib import Path
# lets us call our API
import requests
# builds the web page
import streamlit as st
# our list of file types
from file_types import FILE_TYPES

# where our API is running
API_URL = "http://127.0.0.1:8000"

# shows an Upgrade button in the given spot, and upgrades the file when it's clicked
def show_upgrade_button(spot, file_id, key):
    # stop here until someone clicks; each button needs its own key
    if not spot.button("Upgrade", key=key, width="stretch"):
        return None

    # each message is a button that can't be clicked, so the box stays the same size
    spot.button("⏳ Upgrading...", disabled=True, width="stretch")
    # give people time to read it
    time.sleep(1)

    # ask our API to upgrade the file (POST, because it changes data)
    answer = requests.post(f"{API_URL}/files/{file_id}/upgrade")
    # .ok is True if it worked, and False for errors such as 404
    label = "✅ Upgraded" if answer.ok else "❌ Not upgraded"
    spot.button(label, disabled=True, width="stretch")
    # give back the API's answer, so each tab can decide what to do next
    return answer

# add our own styling to the page
st.html(Path("style.css"))

# the big title at the top
st.title("Post-Quantum Encryption Upgrader")

# make one tab for each part of the page
files_tab, risky_tab, upgrade_tab, progress_tab = st.tabs(
    ["All files", "Riskiest files", "Upgrade", "Progress"]
)


# upgrade any file by its id
with upgrade_tab:
    # title of this tab
    st.header("Upgrade File by ID")

    # put the id box and the button side by side, lined up at the bottom
    id_column, button_column = st.columns([3, 1], vertical_alignment="bottom")
    file_id = id_column.number_input("File id", min_value=1)
    answer = show_upgrade_button(button_column.empty(), file_id, key="upgrade_by_id")

    # None means nobody clicked
    if answer is not None:
        # show the API's message, in green if it worked and red if it didn't
        if answer.ok:
            st.success(answer.json()["message"])
        else:
            st.error(answer.json()["detail"])


# every file, 20 at a time, with filters
with files_tab:
    # title of this tab
    st.header("All Files")

    # put the three boxes side by side
    page_column, encryption_column, type_column = st.columns(3)
    page = page_column.number_input("Page", min_value=1)
    # index=None means nothing is chosen at first, so we show every file
    encryption_type = encryption_column.selectbox("Encryption", ["RSA", "ML-KEM"], index=None, placeholder="All")
    file_type = type_column.selectbox("File type", list(FILE_TYPES), index=None, placeholder="All")

    # ask our API for this page; requests leaves out anything that is None
    all_files = requests.get(f"{API_URL}/files", params={
        "page": page,
        "encryption_type": encryption_type,
        "file_type": file_type,
    }).json()

    # show the files as a table
    st.dataframe(all_files, hide_index=True)


# the riskiest files, each with an Upgrade button
with risky_tab:
    # let people choose how many files to see, starting with 5
    limit = st.number_input("How many files?", min_value=1, max_value=100, value=5)

    # title of this tab
    st.header(f"{limit} Riskiest Files")
    
    # ask our API for the chosen number of riskiest files
    files = requests.get(f"{API_URL}/riskiest-files", params={"limit": limit}).json()

    # show one row for each file
    for file in files:
        # split the row into 3 columns; the first is 2 times wider
        name_column, score_column, button_column = st.columns([2, 1, 1], vertical_alignment="center")
        name_column.write(file["file_name"])
        score_column.write(f'Risk: {file["risk_score"]}')

        # a spot for the button, which the function can change
        button_spot = button_column.empty()
        answer = show_upgrade_button(button_spot, file["id"], key=file["id"])
        # None means nobody clicked
        if answer is not None:
            # stop here if it failed
            answer.raise_for_status()
            # let people see that it worked, then reload the list
            time.sleep(1)
            st.rerun()


# one bar for each department
with progress_tab:
    # title of this tab
    st.header("Upgrade Progress")

    # ask our API for each department's progress
    departments = requests.get(f"{API_URL}/progress").json()

    # show one progress bar for each department
    for department in departments:
        name = department["department"]
        percent = department["percent_upgraded"]
        # the bar goes from 0 to 1, so 19.3% is 0.193
        st.progress(percent / 100, text=f"{name}: {percent}%")