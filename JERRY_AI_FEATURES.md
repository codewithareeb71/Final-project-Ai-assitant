# JERRY AI - Enhanced Features Documentation

## Overview
JERRY AI is now an advanced desktop assistant with multi-agent architecture, permanent memory, system automation, and WhatsApp integration. All features are backward-compatible with existing code.

---

## ✨ NEW FEATURES ADDED

### 1. **SYSTEM CONTROL**
Control your Windows PC through natural language commands:

- **Shutdown**: `jerry shutdown pc` or `jerry shutdown pc in 5 minutes`
- **Restart**: `jerry restart pc` or `jerry restart pc in 10 minutes`
- **Lock**: `jerry lock pc`
- **Sleep**: `jerry sleep pc` or `jerry sleep`
- **Logoff**: `jerry logoff` or `jerry log off`
- **Check Updates**: `jerry check windows updates` or `jerry check updates`
- **System Status**: `jerry show system status` or `jerry cpu usage`

### 2. **APPLICATION LAUNCHER**
Open any installed application with a simple command:

**Web Browsers:**
- `jerry open chrome` / `jerry open google chrome`
- `jerry open firefox` / `jerry open mozilla`
- `jerry open edge` / `jerry open microsoft edge`

**Development Tools:**
- `jerry open vs code` / `jerry open vscode`
- `jerry open code`
- `jerry open powershell` / `jerry open terminal`

**System Tools:**
- `jerry open calculator` / `jerry open calc`
- `jerry open notepad` / `jerry open text editor`
- `jerry open paint`
- `jerry open file explorer` / `jerry open file manager`
- `jerry open task manager` / `jerry open taskmgr`
- `jerry open windows settings` / `jerry open settings`

**Communication:**
- `jerry open whatsapp` (Desktop or Web)
- `jerry open telegram`
- `jerry open discord`

**Media:**
- `jerry open spotify` / `jerry open music`
- `jerry open vlc` / `jerry open media player`

### 3. **FILE MANAGEMENT**
Complete file and folder operations:

**Create:**
- `jerry create file test.txt on desktop`
- `jerry create file notes.md in documents`
- `jerry create folder myfolder on desktop`
- `jerry create directory project in documents`

**Read/View:**
- `jerry read file notes.txt`
- `jerry open file readme.md`
- `jerry show file contents`
- `jerry list files on desktop`
- `jerry list folder contents`

**Search:**
- `jerry find files named document`
- `jerry search files with extension pdf`
- `jerry find txt files on desktop`

**Copy:**
- `jerry copy file from source to destination`

**Rename:**
- `jerry rename file old.txt to new.txt`
- `jerry rename folder folder1 to folder2`

**Move:**
- `jerry move file from downloads to documents`
- `jerry move folder from desktop to backup`

**Delete (with confirmation):**
- `jerry delete file test.txt`
- `jerry remove file old_data.txt`
- `jerry clean temp files`

### 4. **PERMANENT MEMORY**
JERRY AI remembers information between restarts:

**Identity Information (persisted):**
- Assistant Name: `JERRY AI`
- Creator: `Senior Developer Areeb`
- Default User: `Areeb`
- User Query: `jerry what is your name?` → "My name is JERRY AI"
- Creator Query: `jerry who created you?` → "I was created by Senior Developer Areeb"

**Interaction History:**
- All commands and results are automatically saved
- Memory file: `jerry_ai/memory.json`

### 5. **MULTI-AGENT ARCHITECTURE**
JERRY uses an intelligent 4-agent system:

1. **PlannerAgent**: Interprets natural language and creates execution plans
2. **ValidatorAgent**: Checks safety and confirms destructive operations
3. **ExecutorAgent**: Performs the actual tasks safely
4. **MemoryAgent**: Stores and recalls information

### 6. **WHATSAPP INTEGRATION**
Send WhatsApp messages safely:

**Requirements:**
- WhatsApp contacts must be pre-approved in `jerry_ai/whatsapp_contacts.json`
- Unknown contacts are automatically blocked

**Usage:**
- `jerry send message to Areeb saying hello world`
- `jerry send whatsapp message to Hamza with thanks for help`
- Message history is logged in `whatsapp_log.json`

**Approved Contacts Format:**
```json
{
  "contacts": [
    {
      "name": "Areeb",
      "phone": "+1234567890"
    }
  ]
}
```

### 7. **CONFIRMATION PROMPTS**
Destructive operations require user confirmation:
- Shutdown/Restart
- Delete files/folders
- Log off user
- Sleep mode
- Clear temp files

### 8. **NATURAL LANGUAGE UNDERSTANDING**
JERRY understands various command formats:
- `jerry open chrome` ✓
- `jerry launch vs code` ✓
- `jerry start notepad` ✓
- `jerry create a file called test` ✓
- `jerry shutdown in 5 minutes` ✓
- `jerry send message to Areeb saying hello` ✓

### 9. **ERROR HANDLING**
All operations include robust error handling:
- Safe path checking (restricted to home directory)
- Try/except blocks throughout
- Friendly error messages
- Automatic recovery where possible

### 10. **VOICE SUPPORT**
- Voice input via microphone
- Text-to-speech responses
- Available in GUI mode

---

## 🎯 USAGE EXAMPLES

### Example 1: Complete System Update
```
jerry check windows updates
jerry show system status
jerry clean temp files
```

### Example 2: File Organization
```
jerry create folder archive on desktop
jerry copy file important.txt to desktop\archive
jerry list files on desktop
```

### Example 3: System Maintenance
```
jerry check windows updates
jerry show system status
jerry clean temp files
jerry shutdown pc in 10 minutes
```

### Example 4: Communication
```
jerry send message to Areeb saying project is complete
jerry open whatsapp
```

---

## 🔒 SAFETY FEATURES

1. **Path Restrictions**: All file operations restricted to user home directory
2. **Approval Lists**: WhatsApp messages only to approved contacts
3. **Confirmation Prompts**: Destructive operations require confirmation
4. **Safe APIs**: Uses Windows native APIs for system control
5. **Error Recovery**: Automatic fallbacks for failed operations
6. **Activity Logging**: All actions logged in memory and WhatsApp logs

---

## 📁 PROJECT STRUCTURE

```
jerry_ai/
├── __init__.py              # Package initialization
├── agents.py                # Multi-agent orchestration
├── utils.py                 # System utilities & helpers
├── memory.py                # Persistent memory management
├── whatsapp.py              # WhatsApp integration
├── main.py                  # CLI entry point
├── ui.py                    # Tkinter GUI interface
├── memory.json              # Persistent memory store
├── whatsapp_contacts.json   # Approved contacts list
├── whatsapp_log.json        # Message activity log
└── requirements.txt         # Python dependencies
```

---

## 🚀 RUNNING JERRY AI

### GUI Mode (Preferred):
```bash
python -m jerry_ai.main
```

### CLI Mode:
```bash
python -m jerry_ai.main
# Then type: help
```

### Python Import:
```python
from jerry_ai.agents import JerryAssistant
from pathlib import Path

memory_path = Path("memory.json")
contacts_path = Path("whatsapp_contacts.json")
jerry = JerryAssistant(memory_path, contacts_path)

result = jerry.handle_command("what is your name?")
print(result)  # "My name is JERRY AI"
```

---

## 📋 COMMAND REFERENCE

| Category | Commands |
|----------|----------|
| **Identity** | what is your name, who created you, what is your purpose |
| **Shutdown** | shutdown pc, shutdown in X minutes |
| **Restart** | restart pc, reboot pc, restart in X minutes |
| **Lock** | lock pc, lock screen |
| **Sleep** | sleep pc, sleep mode, suspend |
| **Logoff** | logoff, log off, sign off, logout |
| **Updates** | check updates, windows update |
| **Status** | system status, show status, cpu usage, ram usage, disk usage |
| **Apps** | open [app name] |
| **Files** | create file, read file, copy file, move file, delete file, rename file |
| **Folders** | create folder, create directory, rename folder, list folder |
| **Search** | find files, search files |
| **WhatsApp** | send message to [contact] saying [message] |

---

## ⚙️ DEPENDENCIES

```
psutil              # System information
pyttsx3             # Text-to-speech
SpeechRecognition   # Voice input
PyAudio            # Audio support
sounddevice        # Alternative audio backend
```

Install with:
```bash
pip install -r jerry_ai/requirements.txt
```

---

## 🔧 CONFIGURATION

### Memory Defaults (`memory.json`):
```json
{
  "assistant_name": "JERRY AI",
  "user_name": "Areeb",
  "creator": "Senior Developer Areeb",
  "interactions": []
}
```

### WhatsApp Contacts (`whatsapp_contacts.json`):
```json
{
  "contacts": [
    {
      "name": "Areeb",
      "phone": "+1234567890"
    }
  ]
}
```

---

## 📝 NOTES

- All features are **Windows-compatible** only
- File operations are **restricted to user home directory** for safety
- **Backward compatible** with existing JERRY architecture
- **No existing features removed** - only enhanced
- **All settings preserved** between runs
- Voice input requires **microphone** and **PyAudio**

---

## ✅ TESTING

Run the test suite to validate all features:
```bash
python test_jerry_features.py
```

---

## 📧 CONTACT & SUPPORT

For issues or feature requests, contact the development team.

JERRY AI - Smart Desktop Assistance
Created by Senior Developer Areeb
