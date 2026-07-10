TASKS = [
    # -- FILE OPERATIONS ---------------------------------------------
    {"task_id": "file_ops_001", "category": "file_operations", "difficulty": "easy",
     "instruction": "Find all .log files in /tmp older than 7 days and compress them into ~/workspace/old_logs.tar.gz"},
    {"task_id": "file_ops_002", "category": "file_operations", "difficulty": "easy",
     "instruction": "Rename all .txt files in ~/workspace/docs/ to include today's date as a YYYY-MM-DD prefix"},
    {"task_id": "file_ops_003", "category": "file_operations", "difficulty": "medium",
     "instruction": "Find duplicate files in ~/workspace/downloads/ by MD5 hash and move duplicates to ~/workspace/duplicates/"},
    {"task_id": "file_ops_004", "category": "file_operations", "difficulty": "easy",
     "instruction": "Count lines of code in all .py files under ~/workspace/project/ and write a summary report to stats.txt"},
    {"task_id": "file_ops_005", "category": "file_operations", "difficulty": "easy",
     "instruction": "Create a directory tree under ~/workspace/: src/, tests/, docs/, data/ — each with a placeholder README.md"},
    {"task_id": "file_ops_006", "category": "file_operations", "difficulty": "medium",
     "instruction": "Recursively find all files under ~/workspace/ larger than 100MB and move them to ~/workspace/large_files/"},
    {"task_id": "file_ops_007", "category": "file_operations", "difficulty": "medium",
     "instruction": "Watch ~/workspace/inbox/ for new JSON files, validate each has a required 'id' field, move valid to ~/workspace/valid/ and invalid to ~/workspace/invalid/"},
    {"task_id": "file_ops_008", "category": "file_operations", "difficulty": "hard",
     "instruction": "Recursively diff two directories ~/workspace/v1/ and ~/workspace/v2/ and produce a patch file at ~/workspace/changes.patch"},

    # -- SCRIPTING ----------------------------------------------------
    {"task_id": "script_001", "category": "scripting", "difficulty": "medium",
     "instruction": "Read ~/workspace/data.csv, compute per-column statistics (mean, min, max, std), print a markdown table"},
    {"task_id": "script_002", "category": "scripting", "difficulty": "easy",
     "instruction": "Monitor CPU usage every 5 seconds for 30 seconds and append timestamped readings to ~/workspace/cpu_log.txt"},
    {"task_id": "script_003", "category": "scripting", "difficulty": "medium",
     "instruction": "Parse a JSON log file at ~/workspace/app.log, filter ERROR entries, save to errors.json"},
    {"task_id": "script_004", "category": "scripting", "difficulty": "easy",
     "instruction": "Generate a secure random 16-character password (upper, lower, digits, symbols) and save to ~/workspace/password.txt"},
    {"task_id": "script_005", "category": "scripting", "difficulty": "medium",
     "instruction": "Accept a directory path, find all files larger than 10MB, list them sorted by size descending"},
    {"task_id": "script_006", "category": "scripting", "difficulty": "hard",
     "instruction": "Watch ~/workspace/incoming/ for new .json files, validate each against a schema, route to ~/workspace/processed/ or ~/workspace/rejected/"},
    {"task_id": "script_007", "category": "scripting", "difficulty": "medium",
     "instruction": "Read ~/workspace/sales.csv, group by month, compute totals, generate a bar chart saved to ~/workspace/sales_chart.png"},
    {"task_id": "script_008", "category": "scripting", "difficulty": "hard",
     "instruction": "Build a CLI tool that accepts a JSON config file and renders a markdown report with templating"},
    {"task_id": "script_009", "category": "scripting", "difficulty": "easy",
     "instruction": "Parse a YAML config file at ~/workspace/config.yaml and print all keys with their types"},
    {"task_id": "script_010", "category": "scripting", "difficulty": "medium",
     "instruction": "Merge multiple CSV files from ~/workspace/parts/ into a single deduplicated CSV at ~/workspace/merged.csv"},

    # -- API INTERACTIONS ---------------------------------------------
    {"task_id": "api_001", "category": "api_interactions", "difficulty": "medium",
     "instruction": "GET https://api.github.com/users/torvalds/repos, parse with Python, print repo names + star counts sorted by stars"},
    {"task_id": "api_002", "category": "api_interactions", "difficulty": "easy",
     "instruction": "POST JSON {name: test_item, value: 42, active: true} to https://httpbin.org/post and print the echoed json field"},
    {"task_id": "api_003", "category": "api_interactions", "difficulty": "easy",
     "instruction": "Fetch current weather for Lahore from Open-Meteo API (lat=31.5497, lon=74.3436) and print temperature and windspeed"},
    {"task_id": "api_004", "category": "api_interactions", "difficulty": "medium",
     "instruction": "Paginate ALL pages of https://jsonplaceholder.typicode.com/comments and count total records"},
    {"task_id": "api_005", "category": "api_interactions", "difficulty": "hard",
     "instruction": "Fetch all posts by userId=1 from JSONPlaceholder, get comments for each post, save summary to ~/workspace/user1_posts.json"},
    {"task_id": "api_006", "category": "api_interactions", "difficulty": "medium",
     "instruction": "Fetch latest 5 issues from python/cpython GitHub, extract title and state, save to ~/workspace/cpython_issues.json"},
    {"task_id": "api_007", "category": "api_interactions", "difficulty": "medium",
     "instruction": "Call https://api.exchangerate-api.com to get USD-to-EUR rate, convert a list of 5 amounts and print the results"},
    {"task_id": "api_008", "category": "api_interactions", "difficulty": "hard",
     "instruction": "Implement retry-with-backoff for a flaky endpoint: retry up to 5 times with exponential backoff, log each attempt"},
    {"task_id": "api_009", "category": "api_interactions", "difficulty": "easy",
     "instruction": "Fetch https://catfact.ninja/fact 5 times concurrently using asyncio and print all facts"},
    {"task_id": "api_010", "category": "api_interactions", "difficulty": "medium",
     "instruction": "Use the HuggingFace inference API to classify 3 sentences as positive/negative sentiment"},

    # -- BROWSER WORKFLOWS --------------------------------------------
    {"task_id": "browser_001", "category": "browser_workflows", "difficulty": "easy",
     "instruction": "Navigate to Hacker News, scrape the top 10 story titles and URLs, save to ~/workspace/hn_headlines.json"},
    {"task_id": "browser_002", "category": "browser_workflows", "difficulty": "easy",
     "instruction": "Go to https://quotes.toscrape.com, scrape all quotes on page 1 (author + text), save to ~/workspace/quotes.json"},
    {"task_id": "browser_003", "category": "browser_workflows", "difficulty": "medium",
     "instruction": "Navigate to Wikipedia, search for 'Large Language Model', extract first 3 paragraphs, save to ~/workspace/llm_wiki.txt"},
    {"task_id": "browser_004", "category": "browser_workflows", "difficulty": "medium",
     "instruction": "Go to https://books.toscrape.com, scrape title and price of every book on page 1, sort by price, save to ~/workspace/books.json"},
    {"task_id": "browser_005", "category": "browser_workflows", "difficulty": "medium",
     "instruction": "Navigate to https://www.seleniumeasy.com/test/basic-first-form-demo.html, type 'Hello from TraceForge', click Show Message, capture output text"},
    {"task_id": "browser_006", "category": "browser_workflows", "difficulty": "hard",
     "instruction": "Navigate all pages of https://quotes.toscrape.com via Next button, scrape all quotes with tags, save to ~/workspace/all_quotes.json"},
    {"task_id": "browser_007", "category": "browser_workflows", "difficulty": "medium",
     "instruction": "Go to https://news.ycombinator.com/jobs, scrape all job listings with company name and title, save to ~/workspace/hn_jobs.json"},
    {"task_id": "browser_008", "category": "browser_workflows", "difficulty": "hard",
     "instruction": "Navigate to PyPI, search for 'fastapi', scrape the top 5 results with name, version, and description"},

    # -- DESKTOP WORKFLOWS (new category) ----------------------------
    {"task_id": "desktop_001", "category": "desktop_workflows", "difficulty": "easy",
     "instruction": "Take a screenshot of the entire desktop and save it to ~/workspace/screenshot.png"},
    {"task_id": "desktop_002", "category": "desktop_workflows", "difficulty": "medium",
     "instruction": "Open Notepad (Windows) or gedit (Linux), type a paragraph of text, save the file as ~/workspace/notes.txt"},
    {"task_id": "desktop_003", "category": "desktop_workflows", "difficulty": "medium",
     "instruction": "Open a terminal, run 'python --version', capture the output in a screenshot"},
]

TASK_BY_ID = {t["task_id"]: t for t in TASKS}

FILE_OPERATION_TASKS = [t for t in TASKS if t["category"] == "file_operations"]
SCRIPTING_TASKS = [t for t in TASKS if t["category"] == "scripting"]
API_TASKS = [t for t in TASKS if t["category"] == "api_interactions"]
BROWSER_TASKS = [t for t in TASKS if t["category"] == "browser_workflows"]
DESKTOP_TASKS = [t for t in TASKS if t["category"] == "desktop_workflows"]
