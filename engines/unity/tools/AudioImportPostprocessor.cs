// Kit file: engines/unity/tools/AudioImportPostprocessor.cs
// Install: copy to Assets/Editor/Kit/ (Editor folder: never ships in a player build).
// Status: written against the documented AudioImporter API
// (https://docs.unity3d.com/6000.3/Documentation/ScriptReference/AudioImporter.html);
// not yet compiled in a real Unity 6.3 project (engines/unity/audio.md, "미확인").
//
// Applies import settings by folder on the FIRST import of a clip, so the worker that copies files
// (tools/import_audio.py) never has to touch the Inspector, and a later deliberate change by a person
// is kept. These are technical starting values (memory/CPU), not game tuning.
//
//   Assets/Audio/SFX/**, Assets/Audio/UI/**  short one-shots: Decompress On Load + ADPCM, mono for SFX
//   Assets/Audio/Music/**, Assets/Audio/Ambience/**  long loops: Streaming + Vorbis

using UnityEditor;
using UnityEngine;

namespace Kit.EditorTools
{
    public class AudioImportPostprocessor : AssetPostprocessor
    {
        const string AudioRoot = "Assets/Audio/";

        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith(AudioRoot)) return;
            if (!assetImporter.importSettingsMissing) return;

            var importer = (AudioImporter)assetImporter;
            var settings = importer.defaultSampleSettings;
            string category = assetPath.Substring(AudioRoot.Length).Split('/')[0];

            switch (category)
            {
                case "SFX":
                    importer.forceToMono = true; // 3D one-shots are positioned as mono sources anyway
                    settings.loadType = AudioClipLoadType.DecompressOnLoad;
                    settings.compressionFormat = AudioCompressionFormat.ADPCM;
                    break;
                case "UI":
                    settings.loadType = AudioClipLoadType.DecompressOnLoad;
                    settings.compressionFormat = AudioCompressionFormat.ADPCM;
                    break;
                case "Music":
                case "Ambience":
                    importer.loadInBackground = true;
                    settings.loadType = AudioClipLoadType.Streaming;
                    settings.compressionFormat = AudioCompressionFormat.Vorbis;
                    settings.quality = 0.7f;
                    break;
                default:
                    Debug.LogWarning($"[Kit] {assetPath}: unknown audio category '{category}', " +
                                     "Unity defaults kept. Use SFX, UI, Music or Ambience.");
                    return;
            }
            importer.defaultSampleSettings = settings;
        }
    }
}
