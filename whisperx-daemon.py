import os
import time
import whisperx
import gc
import torch

# Configuration
MODEL_NAME = "base"
DEVICE = "cuda"
COMPUTE_TYPE = "float16"
LANGUAGE = "es"

REQUEST_FILE = "/tmp/whisperx_request"
RESPONSE_FILE = "/tmp/whisperx_response"
STATUS_FILE = "/tmp/whisperx_status"
CONFIG_FILE = "/tmp/whisperx_config"

def update_status(status):
    with open(STATUS_FILE, "w") as f:
        f.write(status)

import json

def load_whisper_model(conf):
    model_name = conf.get("model", "base")
    compute_type = conf.get("compute_type", "float16")
    print(f"Loading WhisperX model '{model_name}' ({compute_type}) on {DEVICE}...")
    update_status("processing") # Blue icon while loading
    try:
        model = whisperx.load_model(model_name, DEVICE, compute_type=compute_type, language=LANGUAGE)
        print(f"Model '{model_name}' loaded and ready!")
        update_status("idle")
        return model
    except Exception as e:
        print(f"Error loading model {model_name}: {e}")
        update_status("idle")
        return None

def main():
    # Initial config
    current_config = {"model": "base", "compute_type": "float16"}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                current_config = json.load(f)
        except: pass
    else:
        # Create initial config file
        with open(CONFIG_FILE, "w") as f:
            json.dump(current_config, f)

    model = load_whisper_model(current_config)
    
    while True:
        # 1. Check for config changes (Model Selection)
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    new_config = json.load(f)
                
                # Check if anything changed
                if new_config.get("model") != current_config.get("model") or \
                   new_config.get("compute_type") != current_config.get("compute_type"):
                    
                    print(f"Config change detected: {current_config} -> {new_config}")
                    # Free up memory
                    del model
                    gc.collect()
                    torch.cuda.empty_cache()
                    
                    # Load new model
                    model = load_whisper_model(new_config)
                    if model:
                        current_config = new_config
                    else:
                        print("Falling back to previous model if possible...")
            except Exception as e:
                print(f"Error checking config: {e}")

        # 2. Check for transcription requests
        if os.path.exists(REQUEST_FILE):
            try:
                with open(REQUEST_FILE, "r") as f:
                    audio_path = f.read().strip()
                
                if not audio_path or not os.path.exists(audio_path):
                    print(f"Invalid audio path: {audio_path}")
                    if os.path.exists(REQUEST_FILE): os.remove(REQUEST_FILE)
                    continue

                if model is None:
                    print("No model loaded. Cannot process request.")
                    if os.path.exists(REQUEST_FILE): os.remove(REQUEST_FILE)
                    continue

                print(f"Processing: {audio_path}")
                update_status("processing")
                
                # Transcribe
                audio = whisperx.load_audio(audio_path)
                result = model.transcribe(audio, batch_size=16)
                
                # Combine segments
                text = " ".join([seg["text"] for seg in result["segments"]]).strip()
                
                # Write response
                with open(RESPONSE_FILE, "w") as f:
                    f.write(text)
                
                print(f"Done! Result: {text[:50]}...")
                update_status("done")
                
                # Cleanup request
                if os.path.exists(REQUEST_FILE): os.remove(REQUEST_FILE)
                
            except Exception as e:
                print(f"Error: {e}")
                if os.path.exists(REQUEST_FILE):
                    os.remove(REQUEST_FILE)
                update_status("idle")
        
        time.sleep(0.5) # Slightly slower poll now that we check config too

if __name__ == "__main__":
    main()
