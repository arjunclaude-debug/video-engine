import sys, torch
from TTS.utils.synthesizer import Synthesizer
torch.set_num_threads(2)
S = Synthesizer(tts_checkpoint="hi/fastpitch/best_model.pth", tts_config_path="hi/fastpitch/config.json",
                tts_speakers_file="hi/fastpitch/speakers.pth", vocoder_checkpoint="hi/hifigan/best_model.pth",
                vocoder_config="hi/hifigan/config.json", use_cuda=False)
w = S.tts(sys.argv[1], speaker_name="male")
S.save_wav(w, sys.argv[2])
