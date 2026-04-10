# Network Analysis Labs

A lightweight Flask web app to organise, navigate and run Python network analysis labs directly from the browser — no IDE required.

Built as a companion to a series of hands-on labs on economic sector trade networks using **NetworkX**, **Pandas** and **Matplotlib**.

---

## Features

- **Lab registry** — add any Python script to the sidebar by registering it in `LABS` inside `app.py`
- **In-browser console** — output streams live from the subprocess, line by line, in a terminal-style panel
- **Responsive layout** — sidebar collapses into a drawer on mobile
- **Status indicators** — running / done / error states with visual feedback
- **Safe execution** — only scripts explicitly registered in `LABS` can be run

---

## Project structure

```
project/
├── app.py          # Flask app and lab registry
├── lab1.py         # Hands-On Lab 1 — directed trade network (CAE)
├── lab2.py         # Hands-On Lab 2 — domestic undirected trade network
└── data/
    └── 01-Networks/
        ├── caeivne_vertex.csv
        └── caeivne_edges.csv
```

---

## Getting started

```bash
pip install flask pandas networkx matplotlib
python app.py
```

Then open [http://localhost:5000](http://localhost:5000) in your browser.

---

## Adding a new lab

Register the script in the `LABS` list at the top of `app.py`:

```python
{
    "id":          "lab3",
    "title":       "Hands-On Lab 3",
    "description": "Brief description of what this lab does.",
    "file":        "lab3.py",
    "tags":        ["NetworkX", "Centrality"],
},
```

The card appears in the sidebar automatically on the next server restart.

---

## Labs

| # | Title | Topics |
|---|-------|--------|
| 1 | Directed Trade Network | DiGraph, degree, strength, betweenness centrality |
| 2 | Domestic Trade Network | Undirected graph, aggregation, sparsification, density |