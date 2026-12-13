# Automated Reasoning Chatbot

**Automated Reasoning Chatbot Using Rule-Based Artificial Intelligence** — a Python desktop application built with **Tkinter**, **SQLite**, and a **Forward-Chaining Inference Engine**.

## Features
- Tkinter Desktop GUI with chat bubbles, Send, Clear Chat, Explain Reasoning, Knowledge Base Viewer, and Saved History.
- SQLite Knowledge Base (`database/chatbot.db`) with `facts`, `rules`, `concepts`, and `chat_history` tables.
- Forward-chaining inference engine supporting multi-step IF–THEN rules.
- Honest unknown-question handling (never invents unsupported answers).
- Interactive teaching (`Fact: <fact>` and `IF <cond> THEN <conclusion>`).
- Session conversation memory.

## Folder Structure
```text
Automated_Reasoning_Chatbot/
├── database/
│   └── chatbot.db
├── interface/
│   ├── __init__.py
│   └── chatbot_gui.py
├── modules/
│   ├── __init__.py
│   ├── input_processor.py
│   ├── knowledge_base.py
│   ├── reasoning_engine.py
│   └── response_generator.py
├── tests/
│   └── test_reasoning.py
├── main.py
├── requirements.txt
└── README.md
```

## How to Run
```powershell
cd "d:\AI chat bot\Automated_Reasoning_Chatbot"
python main.py
```

## How to Run Tests
```powershell
cd "d:\AI chat bot\Automated_Reasoning_Chatbot"
python -m unittest discover -s tests -v
```
