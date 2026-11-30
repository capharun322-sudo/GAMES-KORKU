from setuptools import setup

setup(
    name="Malikane",
    version="2.0",
    options={
        "build_apps": {
            "include_patterns": ["assets/*", "sounds/*", "monster.npz", "monster2.npz"],
            "console_apps": {"Malikane": "main.py"},
            "plugins": ["pandagl", "p3openal_audio"],
            "platforms": ["win_amd64"],
            "requirements_path": "requirements.txt",
            "log_filename": "$USER_APPDATA/Malikane/output.log",
            "log_append": False,
        }
    },
)
