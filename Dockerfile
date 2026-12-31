# The recipe for the image that both the API and the web page use.

# start from a small Linux computer that already has Python
FROM python:3.13-slim
# work inside this folder
WORKDIR /project

# install the packages first, so Docker can reuse this step when only our code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy only the folders the app needs, so .env and keys/ never end up in the image
COPY app/ app/
COPY scripts/ scripts/
COPY sql/ sql/
COPY .streamlit/ .streamlit/

# start the API, unless we ask for something else
CMD ["fastapi", "run", "app/api.py"]