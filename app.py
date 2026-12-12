import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

# ---------------------------------------------------------------
# 1. LOAD AND SUMMARISE
# ---------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
# The data file is NOT on GitHub. On Render it is added as a Secret File, which appears at
# /etc/secrets/dashboard_data.csv. On your own computer it sits next to app.py.
DATA_PATHS = [
    "/etc/secrets/dashboard_data.csv",
    os.path.join(HERE, "dashboard_data.csv"),
]
DATA_FILE = next(p for p in DATA_PATHS if os.path.exists(p))
df = pd.read_csv(DATA_FILE)

LEVELS = ["100 level", "200 level", "300 level", "400 level", "500 level"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TIMES = ["Before 10 am", "10 am to 12 noon", "12 noon to 2 pm", "2 pm to 4 pm", "After 4 pm"]
ERES = ["Never", "Rarely", "Sometimes", "Often"]
SAT_COLS = {"sat_seating": "Seating", "sat_power": "Power supply", "sat_internet": "Internet"}

FACULTIES = sorted(df["faculty"].dropna().unique())
LEVELS_PRESENT = [lv for lv in LEVELS if lv in set(df["level"])]

MIN_N = 5  # smallest group size we compare
BLUE = "#2E5C8A"
ORANGE = "#E07B39"


# ---------------------------------------------------------------
# 2. HELPERS
# ---------------------------------------------------------------
def style(fig, title, xtitle="", ytitle=""):
    fig.update_layout(
        title=title,
        template="plotly_white",
        margin=dict(l=40, r=20, t=60, b=40),
        xaxis_title=xtitle,
        yaxis_title=ytitle,
        showlegend=False,
    )
    return fig


def empty_fig(message="No responses match the selected filters"):
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=16))
    fig.update_layout(template="plotly_white", xaxis_visible=False, yaxis_visible=False)
    return fig


def count_multi(series, order=None):
    """Count answers in a multi-select column (answers are separated by ', ')."""
    items = series[series != "Not answered"].str.split(", ").explode().str.strip().str.rstrip(",").str.strip()
    counts = items.value_counts()
    if order is not None:
        counts = counts.reindex(order).fillna(0).astype(int)
    return counts


def kpi(label, value_id):
    return html.Div(
        [html.Div(id=value_id, className="kpi-value"), html.Div(label, className="kpi-label")],
        className="kpi",
    )


def question_card(title, finding_id, graph_ids):
    return html.Div(
        [
            html.H3(title),
            html.Div(id=finding_id, className="finding"),
            html.Div([dcc.Graph(id=g) for g in graph_ids], className="graph-row"),
        ],
        className="card",
    )


# ---------------------------------------------------------------
# 3. LAYOUT
# ---------------------------------------------------------------
app = Dash(__name__, title="Library and E-Resource Use Monitor")
server = app.server  # gunicorn app:server needs this line

app.layout = html.Div(
    [
        html.Div(
            [
                html.H1("Library and E-Resource Use at Veritas University"),
                html.P("SEN 381 Data Science Project, Group 8. Anonymous student survey."),
            ],
            className="header",
        ),
        html.Div(
            [
                html.Div(
                    [
                        html.Label("Faculty"),
                        dcc.Dropdown(FACULTIES, FACULTIES, multi=True, id="faculty"),
                    ],
                    className="filter",
                ),
                html.Div(
                    [
                        html.Label("Level"),
                        dcc.Dropdown(LEVELS_PRESENT, LEVELS_PRESENT, multi=True, id="level"),
                    ],
                    className="filter",
                ),
            ],
            className="filters",
        ),
        html.Div(
            [
                kpi("Responses", "kpi-n"),
                kpi("Frequent users (3+ visits a week)", "kpi-freq"),
                kpi("Average visits per week", "kpi-visits"),
                kpi("Average satisfaction (out of 5)", "kpi-sat"),
            ],
            className="kpi-row",
        ),
        question_card("Q1. How often do students visit, by level and faculty?", "f1", ["g1a", "g1b"]),
        question_card("Q2. Which days and hours are busiest?", "f2", ["g2a", "g2b"]),
        question_card("Q3. How satisfied are students with seats, power and internet?", "f3", ["g3"]),
        question_card("Q4. What are the main reasons for not using the library?", "f4", ["g4"]),
        question_card("Q5. What goes with being a frequent user?", "f5", ["g5"]),
        html.Div(
            "Source: Group 8 survey of Veritas University students. No names or matric numbers were collected.",
            className="footer",
        ),
    ],
    className="page",
)


# ---------------------------------------------------------------
# 4. CALLBACK
# ---------------------------------------------------------------
@app.callback(
    Output("kpi-n", "children"),
    Output("kpi-freq", "children"),
    Output("kpi-visits", "children"),
    Output("kpi-sat", "children"),
    Output("f1", "children"),
    Output("f2", "children"),
    Output("f3", "children"),
    Output("f4", "children"),
    Output("f5", "children"),
    Output("g1a", "figure"),
    Output("g1b", "figure"),
    Output("g2a", "figure"),
    Output("g2b", "figure"),
    Output("g3", "figure"),
    Output("g4", "figure"),
    Output("g5", "figure"),
    Input("faculty", "value"),
    Input("level", "value"),
)
def update(faculties, levels):
    sel = df[df["faculty"].isin(faculties or []) & df["level"].isin(levels or [])]

    if len(sel) == 0:
        msg = "No responses match the selected filters."
        e = empty_fig()
        return ("0", "-", "-", "-", msg, msg, msg, msg, msg, e, e, e, e, e, e, e)

    n = len(sel)
    sel = sel.assign(is_frequent=(sel["frequent_user"] == "Yes").astype(int))
    freq_pct = sel["is_frequent"].mean() * 100
    avg_visits = sel["visits_num"].mean()
    sat = sel[list(SAT_COLS)].mean()
    sat.index = list(SAT_COLS.values())

    # ---- Q1: visits by level and faculty (groups with fewer than MIN_N students are not compared)
    lv = sel.groupby("level")["visits_num"].agg(["mean", "size"])
    lv = lv[lv["size"] >= MIN_N].reindex(LEVELS).dropna().round(2)
    fc = sel.groupby("faculty")["visits_num"].agg(["mean", "size"])
    fc = fc[fc["size"] >= MIN_N].round(2).sort_values("mean")
    named = fc.drop(index="Other", errors="ignore")
    if len(lv) > 0 and len(named) > 0:
        f1 = (
            f"{lv['mean'].idxmax()} students visit most ({lv['mean'].max()} visits a week) and "
            f"{lv['mean'].idxmin()} least ({lv['mean'].min()}). Among named faculties, {named['mean'].idxmax()} visits most "
            f"({named['mean'].max()}) and {named['mean'].idxmin()} least ({named['mean'].min()}). "
            f"Groups with fewer than {MIN_N} students are not compared."
        )
        g1a = style(px.bar(x=lv.index, y=lv["mean"].values, color_discrete_sequence=[BLUE]),
                    "Average visits per week by level", "Level", "Visits per week")
        g1b = style(px.bar(x=fc["mean"].values, y=fc.index, orientation="h", color_discrete_sequence=[BLUE]),
                    "Average visits per week by faculty", "Visits per week", "")
    else:
        f1 = f"Not enough students in each group to compare (each group needs at least {MIN_N})."
        g1a = empty_fig(f1)
        g1b = empty_fig(f1)

    # ---- Q2: busiest days and times
    day_counts = count_multi(sel["visit_days"], DAYS)
    time_counts = sel.loc[sel["visit_time"] != "Not answered", "visit_time"].value_counts().reindex(TIMES).fillna(0).astype(int)
    if day_counts.sum() > 0 and time_counts.sum() > 0:
        f2 = (
            f"{day_counts.idxmax()} is the busiest day ({day_counts.max()} mentions) and "
            f"{day_counts.idxmin()} the quietest ({day_counts.min()}). The busiest time is "
            f"{time_counts.idxmax()} ({time_counts.max()} students)."
        )
    else:
        f2 = "Not enough answers for the selected filters."
    g2a = style(px.bar(x=day_counts.index, y=day_counts.values, color_discrete_sequence=[BLUE]),
                "Days students usually visit", "Day", "Number of students")
    g2b = style(px.bar(x=time_counts.index, y=time_counts.values, color_discrete_sequence=[ORANGE]),
                "Time of day students usually visit", "Time of day", "Number of students")

    # ---- Q3: satisfaction
    sat_sorted = sat.round(2).sort_values()
    f3 = (
        f"{sat_sorted.idxmin()} scores lowest ({sat_sorted.min()} out of 5) and "
        f"{sat_sorted.idxmax()} highest ({sat_sorted.max()} out of 5)."
    )
    g3 = style(px.bar(x=sat_sorted.values, y=sat_sorted.index, orientation="h", color_discrete_sequence=[BLUE]),
               "Average satisfaction (1 = very dissatisfied, 5 = very satisfied)", "Average score out of 5", "")
    g3.update_xaxes(range=[0, 5])

    # ---- Q4: reasons for not using the library
    answered = int((sel["reasons_not_using"] != "Not answered").sum())
    reasons = count_multi(sel["reasons_not_using"])
    if answered > 0 and len(reasons) > 0:
        top = reasons.head(8).sort_values()
        second = f" Next: '{reasons.index[1]}'." if len(reasons) > 1 else ""
        f4 = (
            f"Of the {answered} students who gave reasons, {reasons.iloc[0] / answered * 100:.0f}% said "
            f"'{reasons.index[0]}', the most common.{second}"
        )
        g4 = style(px.bar(x=top.values, y=top.index, orientation="h", color_discrete_sequence=[BLUE]),
                   "Main reasons for not using the library", "Number of students", "")
    else:
        f4 = "No reasons were given for the selected filters."
        g4 = empty_fig()

    # ---- Q5: frequent users
    grp = sel.groupby("eresource_use")["is_frequent"].agg(["mean", "size"])
    rate = (grp[grp["size"] >= MIN_N]["mean"] * 100).reindex(ERES).dropna().round(0)
    if len(rate) > 0:
        f5 = (
            f"{freq_pct:.0f}% of the selected students are frequent users. The rate is highest among students "
            f"who use e-resources '{rate.idxmax()}' ({rate.max():.0f}%)."
        )
        g5 = style(px.bar(x=rate.index, y=rate.values, color_discrete_sequence=[BLUE]),
                   "Share of frequent users by e-resource use", "How often they use e-resources", "% who are frequent users")
    else:
        f5 = f"{freq_pct:.0f}% of the selected students are frequent users."
        g5 = empty_fig("Not enough students to compare")

    return (
        f"{n}", f"{freq_pct:.0f}%", f"{avg_visits:.1f}", f"{sat.mean():.1f}",
        f1, f2, f3, f4, f5,
        g1a, g1b, g2a, g2b, g3, g4, g5,
    )


if __name__ == "__main__":
    app.run(debug=False, port=8050)

