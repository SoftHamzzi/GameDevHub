---
description: Unity C# conventions for {{GAME_TITLE}} (assemblies, serialization, Netcode server authority, ScriptableObject data, tests, build pitfalls). Read before editing or reviewing any .cs file in the Unity project.
globs: ["{{SOURCE_GLOB}}"]
---

# Unity C# conventions ({{GAME_TITLE}}, Unity {{ENGINE_VERSION}})

Facts marked (unverified) come from Unity documentation, not from a run on this project. When a line proves
wrong here, fix it and tell the Lead (kit: `engines/unity/qa-quirks.md`).

## 1. Files and assemblies

- One `MonoBehaviour` or `ScriptableObject` class per file, and the file name equals the class name. Unity
  binds the component to the file name; a mismatch shows "No MonoBehaviour scripts in the file" and a built
  player can fail to load the scene ("level0 is corrupted") (unverified, Unity CLI build reference).
- Namespaces start with `{{GAME_NAMESPACE}}` (`{{GAME_NAMESPACE}}.Shop`, `{{GAME_NAMESPACE}}.Net`).
- Game code lives in assemblies defined by `.asmdef` files (`Assets/Scripts/{{GAME_NAMESPACE}}.asmdef`). A new
  folder of code either belongs to an existing assembly or gets its own `.asmdef` with explicit references.
  Reason: faster recompiles and test assemblies can reference game code.
- Editor-only code (`using UnityEditor;`) lives in a folder named `Editor` (or an Editor-only `.asmdef`), or is
  wrapped in `#if UNITY_EDITOR`. Otherwise the player build fails: `UnityEditor` does not exist in players.
- Never write, copy, rename or delete `.meta` files by hand. The Editor creates them; they hold the asset GUID
  every reference uses. Move or rename an asset together with its `.meta`.

## 2. Serialization and Unity objects

- Inspector fields: `[SerializeField] private T field;` rather than public fields.
- Renaming a serialized field loses its saved values in scenes and prefabs unless you add
  `[FormerlySerializedAs("oldName")]` (namespace `UnityEngine.Serialization`).
- Do not use `?.` or `??` on `UnityEngine.Object` types (`GameObject`, components, assets). Unity overloads
  `==` so a destroyed object compares equal to null, but `?.`/`??` bypass the overload. Use `if (obj != null)`.
- Do not call Unity APIs from constructors or field initializers of `MonoBehaviour`/`ScriptableObject`; use
  `Awake`/`OnEnable`.
- Use `Awaitable` (Unity 6) or coroutines for frame-based waits; no `async void` except Unity event handlers,
  and never `Thread.Sleep` or `Task.Delay` on the main thread.
- When "Enter Play Mode Options" disables domain reload, static fields and static event subscriptions survive
  between Play sessions: reset them in a
  `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]` method
  (unverified, https://docs.unity.com/en-us/engine/6000.0/manual/programming-environment/code-reload-serialization/code-reloading-editor/domain-reloading.md).

## 3. Server authority (Netcode for GameObjects)

Applies when the network model ({{NETWORK_MODEL}}) uses Netcode for GameObjects 2.x
(`com.unity.netcode.gameobjects`). If the project chose another framework, the Lead replaces this section.

- The server decides all gameplay. Gameplay state is in `NetworkVariable<T>` fields with the default
  server write permission, or in server-only code. Clients send input and display.
- RPCs: `[Rpc(SendTo.Server)]` for client requests, `[Rpc(SendTo.ClientsAndHost)]` or `SendTo.Everyone` for
  presentation. The method name must end in `Rpc` (`RequestBuyRpc`); the code generator rejects other names
  (unverified, https://docs.unity3d.com/Packages/com.unity.netcode.gameobjects@2.4/manual/advanced-topics/message-system/rpc.html).
- A server RPC validates every argument (ranges, ownership, distance, cooldown) before changing state.
- Guard state changes with `if (!IsServer) return;`; react to state on clients through
  `NetworkVariable.OnValueChanged`.
- Networked prefabs carry a `NetworkObject` and are registered in the `NetworkManager` prefab list; spawn with
  `NetworkObject.Spawn()` on the server only.
- Moving physics objects: the server simulates; clients show the result through `NetworkTransform` /
  `NetworkRigidbody` interpolation.

## 4. Data-driven

- Items, prices, probability tables, score tables and tuning values are ScriptableObject assets under
  `Assets/Data/`, created through `[CreateAssetMenu]`. Never hard-code them.
- Code never writes to a ScriptableObject asset at runtime: in the Editor the change is saved to the asset file.
  Copy values into runtime state instead.
- Balance numbers in these assets are set by the user by playing, never by AI simulation.

## 5. Text and localization

- Player-visible text comes from `com.unity.localization` String Tables (`LocalizedString`), not from string
  literals in code. Literal strings are for logs and identifiers only.
- Game screen text has no em dash (—); split the content into lines instead.

## 6. Tests (Unity Test Framework)

- EditMode tests (`Assets/Tests/EditMode/`, assembly `{{GAME_NAMESPACE}}.Tests.EditMode`) for rules: fees, wallet,
  saves, card use, state transitions. They run without a scene or player loop.
- PlayMode tests (`Assets/Tests/PlayMode/`, assembly `{{GAME_NAMESPACE}}.Tests.PlayMode`) for behaviour that needs
  frames, physics or a network session; `[UnityTest]` returning `IEnumerator`.
- Namespace `{{ENGINE_TEST_FILTER}}.<Feature>`, class `<Feature>Tests`, method `<Unit>_<Condition>_<Outcome>`.
- Assert player-visible outcomes (wallet amount, item owner, UI text key), never GameObject names, instance IDs,
  `NetworkObjectId`, frame counts or `Update` order.
- Put game rules in plain C# classes that EditMode tests can construct; MonoBehaviours stay thin.

## 7. Build-pitfall list

Mistakes that broke a compile or a player build in this project. Add one line each time a compile or build
fails for a reason that could happen again: the symptom (compiler code), the cause, the fix. Keep it short;
reviewers check changed lines against it.

- (none recorded yet)
