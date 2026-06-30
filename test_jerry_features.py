#!/usr/bin/env python3
"""
Test suite for AI assistant features.
Tests command parsing, planning, validation, and execution.
"""

from pathlib import Path
    from app_config import config
from jerry_ai.agents import PlannerAgent, ValidatorAgent, ExecutorAgent, JerryAssistant
from jerry_ai.memory import MemoryStore


def test_planner():
    """Test PlannerAgent command parsing."""
    print("Testing PlannerAgent...")
    planner = PlannerAgent()
    
    test_cases = [
        ("jerry what is your name", {"intent": "identity", "target": "assistant_name"}),
        ("jerry who created you", {"intent": "identity", "target": "creator"}),
        ("jerry shutdown pc", {"intent": "system", "action": "shutdown"}),
        ("jerry restart pc", {"intent": "system", "action": "restart"}),
        ("jerry lock pc", {"intent": "system", "action": "lock"}),
        ("jerry sleep pc", {"intent": "system", "action": "sleep"}),
        ("jerry logoff", {"intent": "system", "action": "logoff"}),
        ("jerry show system status", {"intent": "system", "action": "status"}),
        ("jerry check updates", {"intent": "system", "action": "check_updates"}),
        ("jerry open chrome", {"intent": "system", "action": "open_app", "app_name": "chrome"}),
        ("jerry open calculator", {"intent": "system", "action": "open_app", "app_name": "calculator"}),
        ("jerry create file test", {"intent": "file", "action": "create"}),
        ("jerry create folder myfolder", {"intent": "file", "action": "create_folder"}),
        ("jerry clean temp files", {"intent": "system", "action": "clean_temp"}),
    ]
    
    for command, expected_keys in test_cases:
        task = planner.plan(command)
        match = all(task.get(k) == v for k, v in expected_keys.items())
        status = "✓" if match else "✗"
        print(f"  {status} {command[:40]:40s} -> {task.get('intent')} {task.get('action', '')}")


def test_validator():
    """Test ValidatorAgent command validation."""
    print("\nTesting ValidatorAgent...")
    validator = ValidatorAgent()
    
    test_cases = [
        ({"intent": "empty"}, False),
        ({"intent": "unknown"}, False),
        ({"intent": "system", "action": "shutdown"}, True),  # needs confirmation
        ({"intent": "system", "action": "lock"}, True),  # allowed, no confirmation
        ({"intent": "file", "action": "delete", "path": Path("test.txt")}, True),  # needs confirmation
        ({"intent": "whatsapp", "action": "send", "contact": "Areeb", "message": "hello"}, True),  # allowed
    ]
    
    for task, should_allow in test_cases:
        result = validator.validate(task)
        allowed = result.get("allowed", False)
        status = "✓" if allowed == should_allow else "✗"
        print(f"  {status} {str(task)[:50]:50s} -> allowed={allowed}, needs_confirmation={result.get('need_confirmation')}")


def test_memory():
    """Test MemoryStore persistence."""
    print("\nTesting MemoryStore...")
    memory_path = Path("test_memory.json")
    
    # Create new memory store
    store = MemoryStore(memory_path)
    print(f"  ✓ Created memory store at {memory_path}")
    
    # Check default values
    assert store.recall("assistant_name") == config.assistant_name
    assert store.recall("creator") == "Senior Developer Areeb"
    assert store.recall("user_name") == "Areeb"
    print(f"  ✓ Default memory values are correct")
    
    # Record interaction
    store.record_interaction("test command", "test result")
    interactions = store.recall("interactions", [])
    assert len(interactions) > 0
    print(f"  ✓ Recorded interaction successfully")
    
    # Clean up
    if memory_path.exists():
        memory_path.unlink()


def test_full_assistant():
    """Test JerryAssistant with sample commands."""
    print("\nTesting JerryAssistant...")
    
    memory_path = Path("test_memory_assistant.json")
    contacts_path = Path("d:\\Mark-XXXIX-main\\jerry_ai\\whatsapp_contacts.json")
    
    assistant = JerryAssistant(memory_path=memory_path, contacts_path=contacts_path)
    
    # Test identity commands (no confirmation needed)
    test_commands = [
        "what is your name",
        "who created you",
        "what is your purpose",
        "help",
    ]
    
    for cmd in test_commands:
        try:
            result = assistant.handle_command(cmd)
            status = "✓" if result and not result.startswith("Error") else "✗"
            print(f"  {status} '{cmd}' -> {result[:40]}")
        except Exception as exc:
            print(f"  ✗ '{cmd}' raised exception: {exc}")
    
    if assistant.whatsapp_agent:
        mama_present = "mama" in assistant.whatsapp_agent.whatsapp.contacts
        print(f"  {'✓' if mama_present else '✗'} Mama is an approved WhatsApp contact")
    
    # Clean up
    if memory_path.exists():
        memory_path.unlink()


def test_whatsapp_agent_planning():
    """Test WhatsApp-related planning and delegation."""
    print("\nTesting WhatsApp planning...")
    planner = PlannerAgent()
    task = planner.plan("jerry send message to Mama saying hello")
    expected = task.get("intent") == "whatsapp" and task.get("delegate") == "whatsapp_agent"
    status = "✓" if expected else "✗"
    print(f"  {status} Delegation for WhatsApp message -> {task}")


if __name__ == "__main__":
    print("=" * 60)
    print(f"{config.assistant_name} AI Feature Test Suite")
    print("=" * 60)
    
    try:
        test_planner()
        test_validator()
        test_memory()
        test_full_assistant()
        test_whatsapp_agent_planning()
        print("\n" + "=" * 60)
        print("✓ All tests completed successfully!")
        print("=" * 60)
    except Exception as exc:
        print(f"\n✗ Test failed with exception: {exc}")
        import traceback
        traceback.print_exc()
