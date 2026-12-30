desktop/
├── pyproject.toml
├── src/
│   └── flash_desktop/
│       ├── __init__.py
│       ├── main.py
│       ├── app.py
│       ├── config.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── client.py        # httpx async client
│       │   ├── auth.py          # login/refresh
│       │   ├── files.py         # upload
│       │   ├── firmwares.py     # register/query
│       │   ├── operations.py    # flash/status
│       │   ├── devices.py       # scan
│       │   └── sse.py           # SSE progress
│       ├── state/
│       │   ├── __init__.py
│       │   ├── app_state.py     # Qt signals for state
│       │   └── token_store.py   # secure token storage (keyring)
│       ├── workers/
│       │   ├── __init__.py
│       │   ├── api_worker.py    # QThreadPool generic async
│       │   ├── upload_worker.py # large file upload
│       │   ├── sse_worker.py    # SSE subscriber
│       │   └── usb_worker.py    # local USB scan
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── main_window.py
│       │   ├── login_dialog.py
│       │   ├── dashboard.py
│       │   ├── firmware_tab.py
│       │   ├── flash_tab.py
│       │   ├── devices_tab.py
│       │   ├── operations_tab.py
│       │   ├── settings_dialog.py
│       │   └── widgets/
│       │       ├── progress_card.py
│       │       ├── partition_table.py
│       │       └── log_viewer.py
│       ├── local/
│       │   ├── __init__.py
│       │   ├── temp_manager.py
│       │   └── engine_bridge.py  # calls engines directly if running local
│       └── resources/
│           ├── icons/
│           └── style.qss