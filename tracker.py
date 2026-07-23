import json
import os
from datetime import datetime
from pathlib import Path

class DayLogSystem:
    def __init__(self):
        self.logs_dir = Path("day_logs")
        self.logs_dir.mkdir(exist_ok=True)
        self.today = datetime.now().strftime("%Y-%m-%d")
        self.log_file = self.logs_dir / f"log_{self.today}.json"
        self.entries = []       
        self.notes = []            
        self.plans = []            
        self.load_entries()
    
    def load_entries(self):
        """Load existing entries for today"""
        if self.log_file.exists():
            with open(self.log_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.entries = data.get('entries', [])
                self.notes = data.get('notes', [])
                self.plans = data.get('plans', [])
                print(f" Loaded {len(self.entries)} entries, {len(self.notes)} notes, and {len(self.plans)} plans for today")
    
    def save_entries(self):
        """Save all entries to file"""
        data = {
            'date': self.today,
            'entries': self.entries,
            'notes': self.notes,
            'plans': self.plans
        }
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_entry(self, text):
        """Add a new entry (what was done)"""
        if text.strip():
            self.entries.append(text.strip())
            self.save_entries()
            print(f"✅ Added entry: {text}")
            return True
        else:
            print("❌ Text cannot be empty!")
            return False
    
    def add_note(self, text):
        """Add a general note for today"""
        if text.strip():
            self.notes.append(text.strip())
            self.save_entries()
            print(f" Added note: {text}")
            return True
        else:
            print("❌ Text cannot be empty!")
            return False
    
    def add_plan(self, text):
        """Add a plan for tomorrow"""
        if text.strip():
            self.plans.append(text.strip())
            self.save_entries()
            print(f" Added plan: {text}")
            return True
        else:
            print("❌ Text cannot be empty!")
            return False
    
    def remove_last_entry(self):
        """Remove the last entry"""
        if self.entries:
            removed = self.entries.pop()
            self.save_entries()
            print(f"🗑️ Removed entry: {removed}")
            return True
        else:
            print("❌ No entries to remove!")
            return False
    
    def remove_last_note(self):
        """Remove the last note"""
        if self.notes:
            removed = self.notes.pop()
            self.save_entries()
            print(f" Removed note: {removed}")
            return True
        else:
            print("❌ No notes to remove!")
            return False
    
    def remove_last_plan(self):
        """Remove the last plan"""
        if self.plans:
            removed = self.plans.pop()
            self.save_entries()
            print(f" Removed plan: {removed}")
            return True
        else:
            print("❌ No plans to remove!")
            return False
    
    def show_full_log(self):
        """Show everything for today"""
        print("\n" + "="*60)
        print(f" DAY LOG - {self.today}")
        print("="*60)
        
        # Show entries (what was done)
        if self.entries:
            print("\n WHAT WAS DONE TODAY:")
            print("-" * 40)
            for i, entry in enumerate(self.entries, 1):
                print(f"{i}. {entry}")
        else:
            print("\n📌 No entries for today yet")
        
        # Show notes
        if self.notes:
            print("\n NOTES FOR TODAY:")
            print("-" * 40)
            for i, note in enumerate(self.notes, 1):
                print(f"{i}. {note}")
        else:
            print("\n No notes for today")
        
        # Show plans for tomorrow
        if self.plans:
            print("\n PLANS FOR TOMORROW:")
            print("-" * 40)
            for i, plan in enumerate(self.plans, 1):
                print(f"{i}. {plan}")
        else:
            print("\n No plans for tomorrow yet")
        
        print("\n" + "="*60)
        print(" #DayLog #Programming #DailyProgress")
        print("="*60)
    
    def generate_twitter_post(self):
        """Generate a post for X (Twitter)"""
        if not self.entries:
            print("❌ No entries to create a post!")
            return
        
        # Build the post
        post = f"Day Log - {self.today}\n\n"
        
        if self.entries:
            post += " What I did today:\n"
            for i, entry in enumerate(self.entries, 1):
                post += f"{i}. {entry}\n"
        
        if self.plans:
            post += f"\n Plans for tomorrow:\n"
            for i, plan in enumerate(self.plans, 1):
                post += f"{i}. {plan}\n"
        
        if self.notes:
            post += f"\n Notes:\n"
            for note in self.notes:
                post += f"- {note}\n"
        
        post += "\n#DayLog #Programming #DailyProgress"
        
        # Show the post
        print("\n" + "="*60)
        print(" READY POST FOR X (TWITTER):")
        print("="*60)
        print(post)
        print("="*60)
        
        # Try to copy to clipboard
        try:
            import pyperclip
            pyperclip.copy(post)
            print("✅ Post copied to clipboard!")
        except ImportError:
            print("ℹ️ Install pyperclip for auto-copy: pip install pyperclip")
        except:
            pass
        
        return post
    
    def show_stats(self):
        """Show statistics"""
        print("\n" + "="*60)
        print(" STATISTICS")
        print("="*60)
        print(f" Date: {self.today}")
        print(f" Entries (done today): {len(self.entries)}")
        print(f" Notes: {len(self.notes)}")
        print(f" Plans (for tomorrow): {len(self.plans)}")
        print(f" Total items: {len(self.entries) + len(self.notes) + len(self.plans)}")
        
        if self.entries:
            avg_len = sum(len(e) for e in self.entries) / len(self.entries)
            print(f" Avg entry length: {avg_len:.1f} chars")
        print("="*60)
    
    def run(self):
        """Main program loop"""
        print("\n" + "="*60)
        print(" DAY LOG SYSTEM")
        print("="*60)
        print(f" Today: {self.today}")
        print("="*60)
        
        while True:
            print("\n🔧 MENU:")
            print("1.  Add entry (what you did today)")
            print("2.  Add note (general notes for today)")
            print("3.  Add plan (for tomorrow)")
            print("4.  Show full log")
            print("5.  Remove last entry")
            print("6.  Generate X (Twitter) post")
            print("7.  Show statistics")
            print("8.  Exit")
            
            choice = input("\nYour choice (1-8): ").strip()
            
            if choice == '1':
                text = input("✏️ What did you do today? ")
                self.add_entry(text)
                
            elif choice == '2':
                text = input("✏️ Enter a note for today: ")
                self.add_note(text)
                
            elif choice == '3':
                text = input("✏️ What are your plans for tomorrow? ")
                self.add_plan(text)
                
            elif choice == '4':
                self.show_full_log()
                
            elif choice == '5':
                print("\n🗑️ What to remove?")
                print("1. Remove last entry (what you did)")
                print("2. Remove last note")
                print("3. Remove last plan")
                sub_choice = input("Your choice (1-3): ").strip()
                
                if sub_choice == '1':
                    self.remove_last_entry()
                elif sub_choice == '2':
                    self.remove_last_note()
                elif sub_choice == '3':
                    self.remove_last_plan()
                else:
                    print("❌ Invalid choice!")
                
            elif choice == '6':
                self.generate_twitter_post()
                
            elif choice == '7':
                self.show_stats()
                
            elif choice == '8':
                print("\n👋 Goodbye! Have a great day!")
                break
                
            else:
                print("❌ Invalid choice. Please try again.")

def main():
    # Check for pyperclip and suggest installing
    try:
        import pyperclip
    except ImportError:
        print("ℹ️ For auto-copy of posts install: pip install pyperclip")
    
    app = DayLogSystem()
    app.run()

if __name__ == "__main__":
    main()
