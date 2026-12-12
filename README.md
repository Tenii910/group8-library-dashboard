# Library and E-Resource Use at Veritas University

A Plotly Dash dashboard for the SEN 381 Group 8 survey. It answers five research questions with interactive charts and two filters (faculty and level). The survey data is NOT stored in this repository (it is listed in .gitignore). On Render it is supplied as a Secret File.

## Run it on your computer

```
python -m venv .venv
.venv\Scripts\activate        (Windows)   or   source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:8050

## Deploy it on Render

1. Push this folder to GitHub (the CSV is ignored, so it is not uploaded).
2. On render.com: New > Web Service, Build command `pip install -r requirements.txt`, Start command `gunicorn app:server`.
3. In the service, go to Environment > Secret Files > Add Secret File. Filename: dashboard_data.csv. Paste the file contents. Save.
4. Wait for the build, then open the .onrender.com link.

The free plan sleeps after 15 minutes without visitors; the first visit after that takes about a minute.
