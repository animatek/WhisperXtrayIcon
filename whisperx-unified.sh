#!/bin/bash

# Unified WhisperX Script - All modes in one configurable script
# Usage: whisperx.sh [mode]
# Modes: ultrafast, balanced (default), accurate, tts

MODE="${1:-balanced}"

# Configuration based on mode
case "$MODE" in
    ultrafast|fast|f)
        MODEL="tiny"
        COMPUTE_TYPE="int8"
        BEAM_SIZE="1"
        BEST_OF="1"
        TEMP="0"
        NO_ALIGN="--no_align"
        BATCH_SIZE="16"
        THREADS="12"
        NOTIFY_TEXT="⚡"
        ;;
    
    accurate|acc|a)
        MODEL="small"
        COMPUTE_TYPE="int8"
        BEAM_SIZE="5"
        BEST_OF="5"
        TEMP="0"
        NO_ALIGN=""
        BATCH_SIZE="4"
        THREADS="8"
        NOTIFY_TEXT="🎯"
        ;;
    
    tts|t)
        MODEL="base"
        COMPUTE_TYPE="int8"
        BEAM_SIZE="2"
        BEST_OF="2"
        TEMP="0"
        NO_ALIGN="--no_align"
        BATCH_SIZE="8"
        THREADS="10"
        NOTIFY_TEXT="🔊"
        USE_TTS="1"
        ;;
    
    balanced|b|*)  # Default
        MODEL="tiny"
        COMPUTE_TYPE="int8"
        BEAM_SIZE="2"
        BEST_OF="2"
        TEMP="0"
        NO_ALIGN="--no_align"
        BATCH_SIZE="16"
        THREADS="12"
        NOTIFY_TEXT="⚖️"
        ;;
esac

# Override with environment variables
MODEL="${WHISPERX_MODEL:-$MODEL}"
USE_TTS="${WHISPERX_TTS:-${USE_TTS:-0}}"
LANGUAGE="${WHISPERX_LANG:-es}"

AUDIO_FILE="/tmp/whisperx_$(date +%s).wav"
OUTPUT_DIR="/tmp"

# Check if already recording
if pgrep -f "arecord.*whisperx_[0-9]*.wav" > /dev/null; then
    echo "processing" > /tmp/whisperx_status
    pkill -f "arecord.*whisperx_[0-9]*.wav"
    notify-send "$NOTIFY_TEXT" "Processing..." -t 1000
    
    sleep 0.3
    AUDIO_FILE=$(ls -t /tmp/whisperx_*.wav 2>/dev/null | head -1)
    
    [ -z "$AUDIO_FILE" ] && { echo "idle" > /tmp/whisperx_status; exit 1; }
    
    OUTPUT_BASE=$(basename "$AUDIO_FILE" .wav)
    
    # Communication with Daemon for instant transcription
    echo "$AUDIO_FILE" > /tmp/whisperx_request
    
    # Check if daemon is running, if not, start it in the background
    if ! pgrep -f "whisperx-daemon.py" > /dev/null; then
        notify-send "WhisperX" "Iniciando motor CUDA (primera vez)..." -t 2000
        SCRIPT_DIR="$(dirname "$(realpath "$0")")"
        nohup uv run --with whisperx --python 3.12 python "$SCRIPT_DIR/whisperx-daemon.py" > /tmp/whisperx_daemon.log 2>&1 &
        # Give it a bit more time to load the model on the first run
        sleep 5
    fi

    # Wait for response
    TIMEOUT=40
    ELAPSED=0
    while [ ! -f /tmp/whisperx_response ] && [ $ELAPSED -lt $TIMEOUT ]; do
        sleep 0.2
        ELAPSED=$((ELAPSED + 1))
    done

    if [ -f /tmp/whisperx_response ]; then
        TEXT=$(cat /tmp/whisperx_response)
        rm -f /tmp/whisperx_response
        
        if [ -n "$TEXT" ]; then
            echo "done" > /tmp/whisperx_status
            # Copy to clipboard
            echo -n "$TEXT" | wl-copy
            
            # Paste directly using ydotool (instant)
            export YDOTOOL_SOCKET="$XDG_RUNTIME_DIR/.ydotool_socket"
            if command -v ydotool > /dev/null; then
                ydotool key 29:1 47:1 47:0 29:0
            elif command -v wtype > /dev/null; then
                wtype -M ctrl v -m ctrl
            else
                notify-send "WhisperX" "Copiado (usa Ctrl+V)" -t 2000
            fi
            
            # Optional TTS feedback
            [ "$USE_TTS" = "1" ] && command -v spd-say &>/dev/null && \
                spd-say -r 10 -p -10 -w "$TEXT" &
        else
            echo "idle" > /tmp/whisperx_status
        fi
    else
        echo "idle" > /tmp/whisperx_status
        notify-send "WhisperX Error" "El motor no ha respondido a tiempo." -t 2000
    fi
    
    rm -f "$AUDIO_FILE"
else
    # Start recording
    echo "recording" > /tmp/whisperx_status
    notify-send "$NOTIFY_TEXT" "🔴" -t 500
    timeout 30 arecord -f S16_LE -r 16000 -c 1 -t wav "$AUDIO_FILE" &
fi