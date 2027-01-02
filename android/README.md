# Miscreant for Android (launcher)

A small WebView app that opens Miscreant full screen. **Termux is still the engine:** it runs `local.py` and `llama-server`, and the app starts them with Termux's `RUN_COMMAND` intent. Models are not included.

## Build

No Gradle needed. On Debian or Ubuntu:

```bash
sudo apt install default-jdk-headless aapt apksigner zipalign dalvik-exchange android-sdk-platform-23
KEYSTORE=/path/to/your.keystore KEYPASS=/path/to/password.txt bash build.sh
```

The APK is written to `out/`. Use your own signing key and keep it out of the repository.

## Notes

- Minimum Android 7.0 (API 24), target API 34.
- Saved files go to Downloads on Android 10 and later.
- Tested on one phone (Xiaomi 13T).
