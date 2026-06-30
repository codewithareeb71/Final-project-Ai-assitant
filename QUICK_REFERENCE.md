# JERRY AI - Quick Reference

## Quick Start

### Launch JERRY
```bash
python -m jerry_ai.main
```

### Say "help" to see all commands
```
> help
```

---

## 30 Most Common Commands

### System Control (6)
1. `jerry shutdown pc` - Shutdown computer
2. `jerry restart pc` - Restart computer
3. `jerry lock pc` - Lock screen
4. `jerry sleep pc` - Sleep mode
5. `jerry logoff` - Log off user
6. `jerry show system status` - Show CPU, RAM, Disk usage

### App Launcher (8)
7. `jerry open chrome` - Open Chrome browser
8. `jerry open vs code` - Open Visual Studio Code
9. `jerry open notepad` - Open Notepad
10. `jerry open calculator` - Open Calculator
11. `jerry open explorer` - Open File Explorer
12. `jerry open powershell` - Open PowerShell terminal
13. `jerry open whatsapp` - Open WhatsApp
14. `jerry open settings` - Open Windows Settings

### File Management (12)
15. `jerry create file test on desktop` - Create new file
16. `jerry read file test.txt` - Read file content
17. `jerry create folder myfolder on desktop` - Create new folder
18. `jerry list files on desktop` - List directory contents
19. `jerry find files named document` - Search for files
20. `jerry copy file test.txt to desktop` - Copy file
21. `jerry rename file old.txt to new.txt` - Rename file
22. `jerry move file test.txt to documents` - Move file
23. `jerry delete file test.txt` - Delete file (with confirmation)
24. `jerry clean temp files` - Clean temporary files
25. `jerry show files on desktop` - List desktop files

### WhatsApp (3)
26. `jerry send message to Areeb saying hello` - Send WhatsApp message
27. `jerry open whatsapp` - Open WhatsApp
28. `jerry send whatsapp message to Hamza with thanks` - Send message

### Info & Help (3)
29. `jerry what is your name` - Get JERRY's name
30. `jerry who created you` - Get creator info

---

## Natural Language Examples

### JERRY understands variations:
```
✓ jerry open chrome
✓ jerry launch chrome
✓ jerry start chrome

✓ jerry shutdown pc
✓ jerry shut down computer
✓ jerry shutdown in 5 minutes

✓ jerry create file test
✓ jerry make file test
✓ jerry new file test

✓ jerry send message to Areeb saying hello
✓ jerry whatsapp Areeb: hello
✓ jerry text Areeb hello
```

---

## Tips & Tricks

### File Paths
- Desktop: `on desktop`
- Documents: `in documents`
- Downloads: `on downloads`
- Pictures: `in pictures`
- Videos: `in videos`

### Scheduled Operations
```
jerry shutdown pc in 5 minutes
jerry restart pc in 10 minutes
```

### System Info
```
jerry show system status      # All info
jerry cpu usage              # CPU only
jerry check updates          # Windows updates
```

### Search Files
```
jerry find files named document          # Search by name
jerry find files with extension pdf      # Search by type
jerry search files on desktop            # Search in location
```

---

## Keyboard Shortcuts (GUI Mode)

- **Enter** - Send command
- **Ctrl+L** - Clear log
- **Mic Button** - Voice input

---

## Error Messages & Solutions

| Error | Solution |
|-------|----------|
| "Access denied" | File is outside home folder |
| "File not found" | Check file path exists |
| "Contact not approved" | Add to whatsapp_contacts.json |
| "Command not understood" | Check syntax or type "help" |
| "PyAudio not found" | Install: `pip install PyAudio` |

---

## Configuration Files

### Memory Location
```
jerry_ai/memory.json
```

### WhatsApp Contacts
```
jerry_ai/whatsapp_contacts.json
```

### WhatsApp Activity Log
```
jerry_ai/whatsapp_log.json
```

---

## Advanced Usage

### Check Memory Content
```python
from pathlib import Path
from jerry_ai.memory import MemoryStore

store = MemoryStore(Path("jerry_ai/memory.json"))
print(store.recall("assistant_name"))  # JERRY AI
print(store.recall("interactions"))    # All commands
```

### Custom Commands
```python
from jerry_ai.agents import JerryAssistant
from pathlib import Path

jerry = JerryAssistant(
    memory_path=Path("memory.json"),
    contacts_path=Path("whatsapp_contacts.json")
)

result = jerry.handle_command("what is your name")
print(result)
```

---

## Safety First

✓ All destructive ops need confirmation
✓ Files restricted to home directory
✓ WhatsApp only to approved contacts
✓ All activity is logged
✓ Graceful error handling

---

## Need Help?

Type in JERRY:
```
help       - Show all available commands
commands   - List command examples
options    - Show usage options
```

Or check: `JERRY_AI_FEATURES.md`
