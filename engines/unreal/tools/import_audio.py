"""Import chosen WAV takes into Unreal as SoundWave assets.

<AUDIO_SOURCE>/<Id>.wav  ->  <AUDIO_DEST>/<AUDIO_PREFIX><Id>   (looping when <Id> ends with AUDIO_LOOP_SUFFIX)

Run by the Lead (editor closed) as a commandlet, or in the open editor's Python console:
  UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script="<abs path>/import_audio.py"
  py "<abs path>/import_audio.py"
Settings come from environment variables (the commandlet passes no usable argv):
  AUDIO_SOURCE       required. Folder of the picked WAVs, relative to the project folder (e.g. SourceAudio/Day3)
                     or absolute. Keep it outside Content/ so the editor never auto-imports raw takes.
  AUDIO_DEST         required. Content path (e.g. /Game/Audio/Day3).
  AUDIO_MATCH        regex that must fullmatch the WAV base name (default: every WAV).
  AUDIO_PREFIX       asset name prefix (default SW_).
  AUDIO_LOOP_SUFFIX  base-name suffix that marks a loop (default Loop).
  AUDIO_REPLACE=1    overwrite existing assets. Without it the run stops before importing anything if one exists.
Prints "audio imported: N -> <AUDIO_DEST>" on success; raises on any missing setting, empty match or failed import.
"""
import os
import re


def plan(source_dir, match, prefix, loop_suffix):
    """[(wav path, asset name, looping)] for every WAV in source_dir whose base name fullmatches `match`, sorted."""
    pattern = re.compile(match)
    wavs = sorted(f[:-4] for f in os.listdir(source_dir) if f.lower().endswith(".wav") and pattern.fullmatch(f[:-4]))
    if not wavs:
        raise RuntimeError(f"no WAV in {source_dir} matches {match!r}")
    return [(os.path.join(source_dir, w + ".wav"), prefix + w, w.endswith(loop_suffix)) for w in wavs]


def main():
    import unreal

    def setting(name, default=None):
        value = os.environ.get(name, default)
        if value is None or value == "":
            raise RuntimeError(f"set env {name}")
        return value

    project = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    source = setting("AUDIO_SOURCE")
    source = source if os.path.isabs(source) else os.path.join(project, source)
    dest = setting("AUDIO_DEST").rstrip("/")
    replace = os.environ.get("AUDIO_REPLACE") == "1"
    items = plan(source, setting("AUDIO_MATCH", ".*"), setting("AUDIO_PREFIX", "SW_"), setting("AUDIO_LOOP_SUFFIX", "Loop"))

    # Refuse before importing anything, so a stopped run leaves no half-imported set.
    if not replace:
        existing = [f"{dest}/{name}" for _, name, _ in items if unreal.EditorAssetLibrary.does_asset_exist(f"{dest}/{name}")]
        if existing:
            raise RuntimeError("already exists (set AUDIO_REPLACE=1 to overwrite): " + ", ".join(existing))

    tasks = []
    for wav, name, _ in items:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", wav)
        task.set_editor_property("destination_path", dest)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", replace)
        task.set_editor_property("save", False)
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    sounds = []
    for _, name, looping in items:
        sound = unreal.load_asset(f"{dest}/{name}")
        if not isinstance(sound, unreal.SoundWave):
            raise RuntimeError(f"import failed: {dest}/{name}")
        sound.set_editor_property("bLooping", looping)
        sounds.append(sound)
    unreal.EditorAssetLibrary.save_loaded_assets(sounds, only_if_is_dirty=False)
    unreal.log(f"audio imported: {len(sounds)} -> {dest}")


if __name__ == "__main__":
    main()
