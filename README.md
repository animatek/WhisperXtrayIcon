# WhisperX Setup on Arch Linux (Instant Version)

This setup is optimized for **CachyOS/Arch Linux** using a daemon-based architecture to achieve **near-instant transcription** (1-2 seconds) by keeping the model loaded in GPU memory.

## 🚀 Key Features
- **Zero Startup Lag**: The model stays in VRAM, eliminating the 14s initial load time.
- **System Tray GUI**: Visual feedback (Gray/Red/Blue/Green) and model selection menu.
- **Dynamic Switching**: Switch between `Tiny`, `Base`, `Small`, `Medium`, and `Large-v3` models on the fly.
- **KDE Plasma Integration**: Automatic pasting using `ydotool` (Wayland compatible).

## 🛠️ Installation

```bash
# 1. Install system dependencies
sudo pacman -S uv ffmpeg alsa-utils wl-clipboard ydotool

# 2. Clone/Prepare the folder
mkdir -p ~/Instalaciones/whisperx-arch
cd ~/Instalaciones/whisperx-arch

# 3. Running the system
# Start the Tray Icon (which will auto-start the daemon if needed)
python whisperx-tray.py
```

## 📂 Project Structure
- `whisperx-unified.sh`: The recording controller. Connect it to a keyboard shortcut (`Meta+0`).
- `whisperx-daemon.py`: The "brain". Stays in background and processes audio via CUDA.
- `whisperx-tray.py`: The user interface. Shows status and provides the model selection menu.
- `whisperx-dictado.desktop`: Desktop entry for autostart.

## ⚙️ Model Presets
| Mode | Model | Precision | Use Case |
|------|-------|-----------|----------|
| **⚡ Ultrafast** | tiny | int8 | Quick commands, fast notes |
| **⚖️ Balanced** | base | fp16 | Daily use, emails |
| **🎯 Accurate** | small | fp16 | Professional documents |
| **🎬 High-Res** | medium| fp16 | High-fidelity transcription |
| **🏆 Studio** | large-v3| fp16 | Maximum accuracy (10GB VRAM) |

---
*Optimized by Antigravity AI for CachyOS + KDE Plasma.*