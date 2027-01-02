# Miscreant
A character-driven AI playground where LLMs become personalities. Meet Miscreant, The Original Rogue. A little trouble. A lot of intelligence.

A console-style, local-first AI front end by Irish Tech Connect. Runs GGUF models with llama.cpp.

## Linux
    bash install.sh
Downloads llama.cpp if missing and adds a launcher. Default models folder: ~/A.I./LLM/Models

## Android (Termux)
    bash install-android.sh
Needs Termux and Termux:Widget from the same source. Allow "Display over other apps"
and set battery use to Unrestricted.

## Files
- local.py: server, model scanning, downloads, chat
- console.html: the interface
- covers/: model art, matched by part of the model's file name
- personas.json: per-model personalities

Change the models folder with the cog in the app (saved to settings.json).

## Online features
Hugging Face downloads, and the Waffler cover (chats through waffler.click).

## Kids, Teens and Adults
The app asks who is playing first. Set the parent PIN yourself before handing over the device, and write down the recovery code it shows.

- **Kids (8 to 12):** approved standard models only, child-friendly instructions, a word filter, and no downloads, settings, agents, protocols, online Waffler or unlock codes.
- **Teens (13 to 17):** standard models only and no word filter. No downloads, adding models or online Waffler. A message about self-harm gets the Childline number. The PIN is needed only if the app was last used in Kids Mode.
- **Adults:** everything. Needs the PIN each time.

Tap Kids before handing the device to a child. This is safer, not childproof: a word list misses things, small models can be wrong, and anyone with access to the files can remove the lock.

Forgot the PIN? Tap Adults, then "Forgot PIN?", and enter the recovery code. If both are lost, delete `family.json` in the app folder.

## Just Chat
Switch between Chat, Write and Code views. The conversation and anything half typed stay put; only the tools change. Agents, Office, Tools and Protocols live here.

## Mimi, books and cards
Mimi is an AI story bot. She and her story friends use Qwen3.5 2B when it is there, otherwise another approved standard model, and are filtered in every mode. Mini books are saved as .md files in `Documents/Miscreant Books`, in a folder per mode.

Character Cards open at 500 XP. Buying spends a separate balance, so lifetime XP and unlocks never drop.

## Lessons
Education answers are in `lessons.json` and ready-made stories in `stories.json`, written in advance so they appear instantly. Story Bots and tutors use your local model, so their answers are not checked. Read aloud uses the voices installed on your device.

## Before publishing
Confirm you have the rights to all artwork in covers/ and badge.jpg. One dolphin image carries a Venice watermark.
