"""Names and conservative write allowlists from hardware experiments."""
from .models import Mode, VideoInput, CameraInput, AudioInput, RecordingFormat, StreamingFormat, FileType, H264Profile
ENUMS = {'mode':(882,Mode), 'video_input':(881,VideoInput), 'camera_input':(869,CameraInput), 'audio_input':(1138,AudioInput), 'recording_format':(613,RecordingFormat), 'recording_file_type':(616,FileType), 'streaming_format':(2149,StreamingFormat), 'streaming_profile':(2151,H264Profile)}
BITRATES = {'recording_bitrate':(614,{500,2000,2500,6000}), 'streaming_bitrate':(2150,{1000,1500,6000})}
AUDIO = {'content_compensation':(1126,{-5,0,5}), 'content_mix':(1129,{-40,-8,0}), 'content_bass':(1130,{-3,0,3}), 'content_treble':(1131,{-3,0,3}), 'content_delay':(1128,{0,20,40}), 'speech_compensation':(1132,{-10,-5,0,5}), 'speech_mix':(1134,{-80,-40,-8,0}), 'speech_bass':(1135,{-3,0,3}), 'speech_treble':(1136,{-3,0,3})}
REQUIRED = {('a',j) for j in (101,104,357,1381,1382,1383,*(v[0] for v in ENUMS.values()),*(v[0] for v in BITRATES.values()),*(v[0] for v in AUDIO.values()))} | {('d',j) for j in (101,103,104,112,113,114)} | {('s',365),('s',2149)}
