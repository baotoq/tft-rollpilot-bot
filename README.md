# TFT RollPilot Bot

TFT RollPilot Bot is a Teamfight Tactics (TFT) bot project focused on shop rerolls. The bot will read the shop from screenshots, identify the champions on offer, and recommend whether to reroll or stop based on a list of target champions.

## MVP

1. Locate the five shop slots in TFT Mobile screenshots at a fixed resolution.
2. Identify the champion in each slot and output the results for comparison with the original screenshot.
3. Use the recognition results and the target champion list to recommend whether to reroll or stop. Test with saved screenshots before connecting an emulator for live screen capture and input.

## Development setup

- **Python 3.12 and `uv`** for managing the environment and dependencies once implementation starts.
- **OpenCV** for image processing and shop-slot detection.
- **TFT Mobile screenshots** for developing and testing recognition.
- **An Android emulator or device with ADB** for live screen capture and input testing.

The repository currently contains the Spec Kit scaffold and Codex configuration. Bot code and run instructions will be added as part of the MVP.
