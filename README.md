# Day Log System

A Python-based daily journal application for tracking accomplishments, notes, and plans. The application automatically organizes entries by date and can generate formatted posts for X (formerly Twitter).

## Features

* Add entries about what you accomplished during the day
* Add general notes and thoughts for the current day
* Add plans and tasks for the next day
* View a complete daily log with all sections organized
* Remove entries, notes, or plans individually
* Generate formatted posts for X with automatic clipboard copying
* View statistics, including total items and average entry length
* Automatically save all data in JSON format
* Organize logs by date with separate files for each day
* Use a clean, menu-driven interface

## Installation

### Prerequisites

* Python 3.6 or higher

### Clone the Repository

```bash
git clone https://github.com/Yrashka200/day-log-system.git
cd day-log-system
```

### Optional Dependency

To enable automatic clipboard copying of generated X posts, install `pyperclip`:

```bash
pip install pyperclip
```

## Running the Application

You can start the application using either of the following commands:

```bash
python day_log.py
```

or:

```bash
python tracker.py
```

## Usage

After launching the application, choose an option from the menu:

* **Add entries** — record what you did today
* **Add notes** — write down general thoughts and notes
* **Add plans** — create plans and tasks for tomorrow
* **View daily log** — see all entries for the current day
* **Generate an X post** — create a formatted post based on your daily log
* **Remove items** — delete entries, notes, or plans
* **View statistics** — see statistics about your daily logs

## Data Storage

All data is stored locally in the `day_logs/` directory.

Each day has a separate JSON file with the following naming format:

```text
log_YYYY-MM-DD.json
```

For example:

```text
log_2026-07-23.json
```

## Project Structure

```text
day-log-system/
├── day_log.py              # Main application file
├── tracker.py              # Alternative application entry point
├── README.md               # Project documentation
└── day_logs/               # Directory for generated daily logs
    └── log_2026-07-23.json
```

## Example Output

When generating an X post, the application creates a formatted message similar to:

```text
Day Log - YYYY-MM-DD

What I did today:
1. Completed project milestone
2. Wrote documentation

Plans for tomorrow:
1. Review pull requests
2. Start a new feature

#DayLog #Programming #DailyProgress
```

## License

This project is licensed under the [MIT License](https://opensource.org/licenses/MIT).

