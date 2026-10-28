# Instructions for GitHub Copilot / GPT

## Goal
We need to populate the placeholder text files in the `bare_acts/` directory with the actual text of Indian statutes. 

## Context
The user has a local directory structure:
```text
bare_acts/
├── constitutional/
│   ├── constitution_of_india.txt
│   └── representation_of_the_people_act_1951.txt
├── corporate/
│   ├── arbitration_and_conciliation_act_1996.txt
│   ├── companies_act_2013.txt
│   └── insolvency_and_bankruptcy_code_2016.txt
└── taxation/
    ├── central_goods_and_services_tax_act_2017.txt
    ├── customs_act_1962.txt
    └── income_tax_act_1961.txt
```

## Task for Copilot / GPT
Since Indian Bare Acts are notoriously difficult to scrape from official government sites due to CAPTCHAs, please provide the user with ONE of the following solutions:

1. **A Web Scraping Script**: Write a Python script using `requests` and `BeautifulSoup` that scrapes the text of these Acts from a more accessible platform like **IndianKanoon.org** (e.g., searching for the Act name and pulling the sections) or from known open-source GitHub repositories containing Indian laws in Markdown.
2. **Direct Text Generation (If using GPT-4 with Browsing)**: If you are an LLM with live web browsing capabilities, please fetch the text for "The Constitution of India (Articles 12 to 35 - Fundamental Rights)" and the "Arbitration and Conciliation Act, 1996", and save them directly into the respective files using your file-writing tools.
3. **API Integration**: If you know of a public API for Indian Bare Acts, write the Python script to fetch the JSON/Text and populate these text files automatically.

Please write the Python scraper script so the user can run it to fetch the laws!

