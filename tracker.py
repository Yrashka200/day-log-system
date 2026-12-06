import json
import os
import csv
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from collections import Counter, defaultdict

try:
    import pyperclip
    HAS_CLIPBOARD = True
except ImportError:
    HAS_CLIPBOARD = False


# ---------- Constants ----------
PRIORITIES = ("low", "medium", "high")
PRIORITY_ICONS = {"low": "🟢", "medium": "🟡", "high": "🔴"}
MOODS = {
    "1": "😢 Terrible",
    "2": "😕 Bad",
    "3": "😐 Okay",
    "4": "🙂 Good",
    "5": "😄 Amazing",
}
POST_HASHTAGS = "#DayLog #Programming #DailyProgress"


class DayLogSystem:
    def __init__(self, base_dir: str = "day_logs"):
        self.logs_dir = Path(base_dir)
        self.logs_dir.mkdir(exist_ok=True)

        self.backup_dir = self.logs_dir / ".backups"
        self.backup_dir.mkdir(exist_ok=True)

        self.export_dir = Path("exports")
        self.export_dir.mkdir(exist_ok=True)

        self.today = datetime.now().strftime("%Y-%m-%d")
        self.log_file = self.logs_dir / f"log_{self.today}.json"

        self.entries = []   # {"text", "tags", "priority", "time_spent", "timestamp"}
        self.notes = []
        self.plans = []     # {"text", "tags", "priority", "timestamp"}
        self.habits = {}    # {"habit_name": True/False}
        self.mood = None

        self.load_entries()

    # ---------------- Persistence ----------------
    def load_entries(self):
        if self.log_file.exists():
            try:
                with open(self.log_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.entries = [self._normalize_entry(e) for e in data.get("entries", [])]
                self.notes = data.get("notes", [])
                self.plans = [self._normalize_plan(p) for p in data.get("plans", [])]
                self.habits = data.get("habits", {})
                self.mood = data.get("mood")
                print(
                    f"✅ Loaded {len(self.entries)} entries, "
                    f"{len(self.notes)} notes, {len(self.plans)} plans"
                )
            except (json.JSONDecodeError, KeyError) as e:
                print(f"⚠️ Corrupted log file, starting fresh: {e}")

    def _normalize_entry(self, entry):
        """Backward compatibility: accept plain strings or new dict format."""
        if isinstance(entry, str):
            return {"text": entry, "tags": [], "priority": "medium",
                    "time_spent": 0, "timestamp": datetime.now().isoformat()}
        return {
            "text": entry.get("text", ""),
            "tags": entry.get("tags", []),
            "priority": entry.get("priority", "medium"),
            "time_spent": entry.get("time_spent", 0),
            "timestamp": entry.get("timestamp", datetime.now().isoformat()),
        }

    def _normalize_plan(self, plan):
        if isinstance(plan, str):
            return {"text": plan, "tags": [], "priority": "medium",
                    "timestamp": datetime.now().isoformat()}
        return {
            "text": plan.get("text", ""),
            "tags": plan.get("tags", []),
            "priority": plan.get("priority", "medium"),
            "timestamp": plan.get("timestamp", datetime.now().isoformat()),
        }

    def save_entries(self):
        data = {
            "date": self.today,
            "entries": self.entries,
            "notes": self.notes,
            "plans": self.plans,
            "habits": self.habits,
            "mood": self.mood,
            "updated_at": datetime.now().isoformat(),
        }
        tmp = self.log_file.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        tmp.replace(self.log_file)
        self._backup_daily()

    def _backup_daily(self):
        """Keep one backup per day (overwritten on each save)."""
        backup = self.backup_dir / f"log_{self.today}.bak.json"
        try:
            shutil.copy2(self.log_file, backup)
        except OSError:
            pass

    # ---------------- Helpers ----------------
    @staticmethod
    def _parse_tags(raw: str):
        return [t.strip().lower() for t in raw.replace(",", " ").split() if t.strip()]

    @staticmethod
    def _format_item(item):
        """Format an entry/plan for display."""
        icon = PRIORITY_ICONS.get(item.get("priority", "medium"), "⚪")
        tags = item.get("tags", [])
        tag_str = f" [{' '.join('#' + t for t in tags)}]" if tags else ""
        time_str = ""
        if item.get("time_spent"):
            time_str = f" ⏱️{item['time_spent']}m"
        return f"{icon} {item['text']}{tag_str}{time_str}"

    def _prompt_priority(self):
        raw = input("Priority (1=low, 2=medium, 3=high) [2]: ").strip() or "2"
        return {"1": "low", "2": "medium", "3": "high"}.get(raw, "medium")

    # ---------------- Entry methods ----------------
    def add_entry(self, text, tags=None, priority="medium", time_spent=0):
        if not text.strip():
            print("❌ Text cannot be empty!")
            return False
        self.entries.append({
            "text": text.strip(),
            "tags": tags or [],
            "priority": priority,
            "time_spent": time_spent,
            "timestamp": datetime.now().isoformat(),
        })
        self.save_entries()
        print(f"✅ Added entry: {text}")
        return True

    def add_note(self, text):
        if not text.strip():
            print("❌ Text cannot be empty!")
            return False
        self.notes.append(text.strip())
        self.save_entries()
        print(f"📝 Added note: {text}")
        return True

    def add_plan(self, text, tags=None, priority="medium"):
        if not text.strip():
            print("❌ Text cannot be empty!")
            return False
        self.plans.append({
            "text": text.strip(),
            "tags": tags or [],
            "priority": priority,
            "timestamp": datetime.now().isoformat(),
        })
        self.save_entries()
        print(f"🎯 Added plan: {text}")
        return True

    def complete_plan(self, index):
        """Move a plan into entries as completed work."""
        if not (1 <= index <= len(self.plans)):
            print("❌ Invalid plan index.")
            return False
        plan = self.plans.pop(index - 1)
        self.entries.append({
            "text": plan["text"] + " ✅",
            "tags": plan.get("tags", []),
            "priority": plan.get("priority", "medium"),
            "time_spent": 0,
            "timestamp": datetime.now().isoformat(),
        })
        self.save_entries()
        print(f"🎉 Plan completed and moved to entries: {plan['text']}")
        return True

    def edit_entry(self, index, new_text):
        if 1 <= index <= len(self.entries):
            self.entries[index - 1]["text"] = new_text.strip()
            self.save_entries()
            print("✏️ Entry updated.")
            return True
        print("❌ Invalid index.")
        return False

    def remove_last_entry(self):
        if self.entries:
            removed = self.entries.pop()
            self.save_entries()
            print(f"🗑️ Removed entry: {removed['text']}")
            return True
        print("❌ No entries to remove!")
        return False

    def remove_last_note(self):
        if self.notes:
            removed = self.notes.pop()
            self.save_entries()
            print(f"🗑️ Removed note: {removed}")
            return True
        print("❌ No notes to remove!")
        return False

    def remove_last_plan(self):
        if self.plans:
            removed = self.plans.pop()
            self.save_entries()
            print(f"🗑️ Removed plan: {removed['text']}")
            return True
        print("❌ No plans to remove!")
        return False

    # ---------------- Mood & Habits ----------------
    def set_mood(self):
        print("\nHow do you feel today?")
        for k, v in MOODS.items():
            print(f"  {k}. {v}")
        choice = input("Choice (1-5): ").strip()
        if choice in MOODS:
            self.mood = MOODS[choice]
            self.save_entries()
            print(f"✅ Mood logged: {self.mood}")
        else:
            print("❌ Invalid choice.")

    def manage_habits(self):
        print("\n🔁 Habit Tracker")
        print("Type a habit name to toggle it (empty to finish).")
        while True:
            if self.habits:
                print("\nCurrent habits:")
                for name, done in self.habits.items():
                    mark = "✅" if done else "⬜"
                    print(f"  {mark} {name}")
            name = input("\nHabit name: ").strip().lower()
            if not name:
                break
            self.habits[name] = not self.habits.get(name, False)
            self.save_entries()
            print(f"Toggled: {name} → {self.habits[name]}")

    # ---------------- Display ----------------
    def show_full_log(self):
        print("\n" + "=" * 62)
        print(f" 📅 DAY LOG — {self.today}")
        print("=" * 62)

        if self.mood:
            print(f"\nMood: {self.mood}")

        print("\n✅ WHAT WAS DONE TODAY:")
        print("-" * 40)
        if self.entries:
            for i, entry in enumerate(self.entries, 1):
                print(f"{i}. {self._format_item(entry)}")
        else:
            print("📌 No entries for today yet")

        if self.habits:
            print("\n🔁 HABITS:")
            print("-" * 40)
            for name, done in self.habits.items():
                print(f"  {'✅' if done else '⬜'} {name}")

        if self.notes:
            print("\n📝 NOTES:")
            print("-" * 40)
            for i, note in enumerate(self.notes, 1):
                print(f"{i}. {note}")

        if self.plans:
            print("\n🎯 PLANS FOR TOMORROW:")
            print("-" * 40)
            for i, plan in enumerate(self.plans, 1):
                print(f"{i}. {self._format_item(plan)}")

        print("\n" + "=" * 62)
        print(POST_HASHTAGS)
        print("=" * 62)

    # ---------------- Statistics ----------------
    def show_stats(self):
        print("\n" + "=" * 62)
        print(" 📊 STATISTICS — TODAY")
        print("=" * 62)
        total_time = sum(e.get("time_spent", 0) for e in self.entries)
        print(f" Date:            {self.today}")
        print(f" Entries:         {len(self.entries)}")
        print(f" Notes:           {len(self.notes)}")
        print(f" Plans:           {len(self.plans)}")
        print(f" Habits tracked:  {len(self.habits)}")
        print(f" Habits done:     {sum(1 for v in self.habits.values() if v)}")
        print(f" Total time:      {total_time} min")
        print(f" Mood:            {self.mood or '—'}")

        if self.entries:
            avg_len = sum(len(e["text"]) for e in self.entries) / len(self.entries)
            print(f" Avg entry len:   {avg_len:.1f} chars")

            tag_counts = Counter(t for e in self.entries for t in e.get("tags", []))
            if tag_counts:
                print("\n 🏷️ Top tags:")
                for tag, cnt in tag_counts.most_common(5):
                    print(f"   #{tag}: {cnt}")

            priority_counts = Counter(e.get("priority", "medium") for e in self.entries)
            print("\n ⚡ By priority:")
            for prio in PRIORITIES:
                if priority_counts.get(prio):
                    print(f"   {PRIORITY_ICONS[prio]} {prio}: {priority_counts[prio]}")
        print("=" * 62)

    def weekly_stats(self):
        """Aggregate stats for the last 7 days."""
        print("\n" + "=" * 62)
        print(" 📈 LAST 7 DAYS")
        print("=" * 62)
        total_entries = total_notes = total_plans = 0
        total_minutes = 0
        active_days = 0
        best_day = ("—", 0)

        for i in range(7):
            day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            path = self.logs_dir / f"log_{day}.json"
            if not path.exists():
                continue
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                e_count = len(data.get("entries", []))
                n_count = len(data.get("notes", []))
                p_count = len(data.get("plans", []))
                minutes = sum(
                    (e.get("time_spent", 0) if isinstance(e, dict) else 0)
                    for e in data.get("entries", [])
                )
                total_entries += e_count
                total_notes += n_count
                total_plans += p_count
                total_minutes += minutes
                if e_count > 0:
                    active_days += 1
                    if e_count > best_day[1]:
                        best_day = (day, e_count)
                bar = "█" * min(e_count, 20)
                print(f"  {day}  {bar or '·'} ({e_count})")
            except (json.JSONDecodeError, OSError):
                continue

        print("-" * 62)
        print(f" Active days:    {active_days}/7")
        print(f" Total entries:  {total_entries}")
        print(f" Total notes:    {total_notes}")
        print(f" Total plans:    {total_plans}")
        print(f" Total minutes:  {total_minutes}")
        print(f" Best day:       {best_day[0]} ({best_day[1]} entries)")

        # Streak counter
        streak = 0
        for i in range(365):
            day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            path = self.logs_dir / f"log_{day}.json"
            if not path.exists():
                break
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("entries"):
                    streak += 1
                else:
                    break
            except (json.JSONDecodeError, OSError):
                break
        print(f" 🔥 Current streak: {streak} day(s)")
        print("=" * 62)

    # ---------------- Search ----------------
    def search(self):
        query = input("🔍 Search query: ").strip().lower()
        if not query:
            return
        print(f"\nResults for '{query}':")
        found = 0
        for path in sorted(self.logs_dir.glob("log_*.json"), reverse=True):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue
            day = data.get("date", path.stem)
            for kind in ("entries", "notes", "plans"):
                for item in data.get(kind, []):
                    text = item if isinstance(item, str) else item.get("text", "")
                    if query in text.lower():
                        found += 1
                        print(f"  [{day}] ({kind[:-1]}) {text}")
        if found == 0:
            print("  No matches found.")
        else:
            print(f"\n✅ {found} match(es) found.")

    # ---------------- Export ----------------
    def export_markdown(self):
        md_path = self.export_dir / f"log_{self.today}.md"
        lines = [f"# Day Log — {self.today}", ""]
        if self.mood:
            lines.append(f"**Mood:** {self.mood}\n")
        if self.entries:
            lines.append("## ✅ What I Did")
            for e in self.entries:
                lines.append(f"- {self._format_item(e)}")
            lines.append("")
        if self.habits:
            lines.append("## 🔁 Habits")
            for name, done in self.habits.items():
                lines.append(f"- [{'x' if done else ' '}] {name}")
            lines.append("")
        if self.notes:
            lines.append("## 📝 Notes")
            for n in self.notes:
                lines.append(f"- {n}")
            lines.append("")
        if self.plans:
            lines.append("## 🎯 Plans for Tomorrow")
            for p in self.plans:
                lines.append(f"- {self._format_item(p)}")
            lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"✅ Exported Markdown to {md_path}")

    def export_csv(self):
        csv_path = self.export_dir / f"log_{self.today}.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["type", "text", "tags", "priority", "time_spent", "timestamp"])
            for e in self.entries:
                w.writerow(["entry", e["text"], ",".join(e["tags"]),
                            e["priority"], e["time_spent"], e["timestamp"]])
            for n in self.notes:
                w.writerow(["note", n, "", "", "", ""])
            for p in self.plans:
                w.writerow(["plan", p["text"], ",".join(p["tags"]),
                            p["priority"], "", p["timestamp"]])
        print(f"✅ Exported CSV to {csv_path}")

    def export_html(self):
        html_path = self.export_dir / f"log_{self.today}.html"
        def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        items = "".join(
            f"<li>{esc(self._format_item(e))}</li>" for e in self.entries
        ) or "<li><em>No entries</em></li>"
        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Day Log {self.today}</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; }}
h1 {{ border-bottom: 2px solid #333; }}
li {{ margin: .3rem 0; }}
</style></head><body>
<h1>Day Log — {self.today}</h1>
<h2>✅ What I Did</h2><ul>{items}</ul>
</body></html>"""
        html_path.write_text(html, encoding="utf-8")
        print(f"✅ Exported HTML to {html_path}")

    # ---------------- Social Posts ----------------
    def generate_post(self, platform="x"):
        if not self.entries:
            print("❌ No entries to create a post!")
            return None
        hashtags = POST_HASHTAGS
        if platform == "linkedin":
            post = f"Day Log — {self.today}\n\nToday I worked on:\n"
            for i, e in enumerate(self.entries, 1):
                post += f"{i}. {e['text']}\n"
            if self.plans:
                post += "\nTomorrow's focus:\n"
                for i, p in enumerate(self.plans, 1):
                    post += f"{i}. {p['text']}\n"
            post += f"\nGrateful for the progress. {hashtags}"
        else:  # X / Twitter
            post = f"📅 Day Log — {self.today}\n\n"
            post += "✅ What I did today:\n"
            for i, e in enumerate(self.entries, 1):
                post += f"{i}. {e['text']}\n"
            if self.plans:
                post += "\n🎯 Plans for tomorrow:\n"
                for i, p in enumerate(self.plans, 1):
                    post += f"{i}. {p['text']}\n"
            if self.notes:
                post += "\n📝 Notes:\n"
                for n in self.notes:
                    post += f"- {n}\n"
            post += f"\n{hashtags}"

        print("\n" + "=" * 62)
        print(f" 📣 READY POST FOR {platform.upper()}")
        print("=" * 62)
        print(post)
        print("=" * 62)

        if HAS_CLIPBOARD:
            try:
                pyperclip.copy(post)
                print("✅ Post copied to clipboard!")
            except Exception:
                pass
        else:
            print("ℹ️ Install pyperclip for auto-copy: pip install pyperclip")
        return post

    def generate_multi_platform(self):
        for platform in ("x", "linkedin"):
            self.generate_post(platform)
            print()

    # ---------------- Menu ----------------
    def run(self):
        print("\n" + "=" * 62)
        print(" 📓 DAY LOG SYSTEM — Enhanced Edition")
        print("=" * 62)
        print(f" Today: {self.today}")
        print("=" * 62)

        while True:
            print("""
🔧 MENU:
 1. ✅ Add entry (what you did today)
 2. 📝 Add note
 3. 🎯 Add plan for tomorrow
 4. 📖 Show full log
 5. 🗑️ Remove last entry
 6. 📣 Generate social post (X / LinkedIn)
 7. 📊 Today's statistics
 8. 📈 Last 7 days + streak
 9. 😊 Log mood
10. 🔁 Manage habits
11. 🔍 Search across all logs
12. 💾 Export (MD / CSV / HTML)
13. 🎉 Complete a plan (move to entries)
14. ✏️ Edit an entry
15. 🚪 Exit""")

            choice = input("\nYour choice (1-15): ").strip()

            if choice == "1":
                text = input("✏️ What did you do? ")
                tags = self._parse_tags(input("🏷️ Tags (space/comma separated, optional): "))
                prio = self._prompt_priority()
                time_raw = input("⏱️ Time spent (minutes, optional): ").strip()
                minutes = int(time_raw) if time_raw.isdigit() else 0
                self.add_entry(text, tags, prio, minutes)

            elif choice == "2":
                self.add_note(input("✏️ Note: "))

            elif choice == "3":
                text = input("✏️ Plan for tomorrow: ")
                tags = self._parse_tags(input("🏷️ Tags (optional): "))
                prio = self._prompt_priority()
                self.add_plan(text, tags, prio)

            elif choice == "4":
                self.show_full_log()

            elif choice == "5":
                print("\n🗑️ What to remove?")
                print("1. Entry  2. Note  3. Plan")
                sub = input("Choice (1-3): ").strip()
                {"1": self.remove_last_entry,
                 "2": self.remove_last_note,
                 "3": self.remove_last_plan}.get(sub, lambda: print("❌ Invalid."))()

            elif choice == "6":
                self.generate_multi_platform()

            elif choice == "7":
                self.show_stats()

            elif choice == "8":
                self.weekly_stats()

            elif choice == "9":
                self.set_mood()

            elif choice == "10":
                self.manage_habits()

            elif choice == "11":
                self.search()

            elif choice == "12":
                print("\n1. Markdown  2. CSV  3. HTML  4. All")
                sub = input("Choice (1-4): ").strip()
                if sub in ("1", "4"): self.export_markdown()
                if sub in ("2", "4"): self.export_csv()
                if sub in ("3", "4"): self.export_html()
                if sub not in ("1", "2", "3", "4"): print("❌ Invalid.")

            elif choice == "13":
                if not self.plans:
                    print("❌ No plans to complete.")
                    continue
                print("\nPlans:")
                for i, p in enumerate(self.plans, 1):
                    print(f"  {i}. {self._format_item(p)}")
                raw = input("Plan # to complete: ").strip()
                if raw.isdigit():
                    self.complete_plan(int(raw))
                else:
                    print("❌ Invalid number.")

            elif choice == "14":
                if not self.entries:
                    print("❌ No entries to edit.")
                    continue
                for i, e in enumerate(self.entries, 1):
                    print(f"  {i}. {self._format_item(e)}")
                raw = input("Entry # to edit: ").strip()
                if raw.isdigit() and 1 <= int(raw) <= len(self.entries):
                    new_text = input("New text: ")
                    self.edit_entry(int(raw), new_text)
                else:
                    print("❌ Invalid number.")

            elif choice == "15":
                print("\n👋 Goodbye! Keep up the great work!")
                break
            else:
                print("❌ Invalid choice. Please try again.")


def main():
    if not HAS_CLIPBOARD:
        print("ℹ️ For auto-copy of posts: pip install pyperclip")
    app = DayLogSystem()
    app.run()


if __name__ == "__main__":
    main()
