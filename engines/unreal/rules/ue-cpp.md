---
description: UE C++ conventions for {{GAME_TITLE}} (reflection macros, replication, RPC naming, data-driven values, build pitfalls). Read before editing or reviewing anything under {{UE_PROJECT_DIR}}/Source.
globs: ["{{SOURCE_GLOB}}"]
---

# UE C++ conventions (this project)

Every build pitfall below broke a real build once (kit lesson L23).

## Code shape

- Gameplay classes carry reflection macros (`UCLASS`, `USTRUCT`, `UPROPERTY`, `UFUNCTION`).
- UObject pointer members are `UPROPERTY()` + `TObjectPtr<T>`; use `TWeakObjectPtr<T>` only to observe
  something you do not own. A raw `UObject*` member without `UPROPERTY` can be garbage-collected under you.
- Headers forward-declare; `#include` goes in the `.cpp`. Headers included everywhere make every edit a
  long rebuild.
- Data: items, prices, probabilities and tuning live in DataTable/DataAsset assets read through
  `UPROPERTY` references, never as literals in C++. Each config asset has a validation function and a test
  (see the project's data docs).
- Platform: Windows (Win64).

## Network (when the game is multiplayer: {{NETWORK_MODEL}})

- The server decides gameplay. Change replicated state only where `HasAuthority()` is true; inside an
  `UActorComponent` use `GetOwner()->HasAuthority()` (a component has no `HasAuthority()` of its own).
- Replicated variables that clients react to use `ReplicatedUsing=OnRep_<Name>`.
- RPC prefixes: `Server_`, `Client_`, `Multicast_`. Frequent cosmetic RPCs are `Unreliable`; state changes
  are `Reliable`. A `Server_` RPC validates client-supplied values before using them.
- Physics objects replicate with server authority; clients interpolate for display.
- Presentation (sound, VFX) never runs on a dedicated server (`GetNetMode() == NM_DedicatedServer` early
  return) and never changes game state.
- Never send a `Reliable` RPC every tick: a connection holds at most `RELIABLE_BUFFER` (512) unacknowledged
  reliable bunches and a client that overflows it is disconnected (`NetConnection.h`, `DataChannel.cpp`).
- A `Multicast_` RPC is not replayed to a client that joins later or becomes relevant later. State that must
  survive (door open, switch on) lives in a replicated property; the multicast only plays the transition.
- An `OnRep_` function must be safe to run again with the same value (a relevancy change re-sends state and
  calls it again) and must not assume the previous value is the one it last saw.
  Guard a one-shot effect (sound, particle) with a replicated sequence number so a re-sent state does not replay it.
- Never read or write `NetUpdateFrequency` / `MinNetUpdateFrequency` directly: the public members are
  deprecated since 5.5 (`Actor.h`). Use the getter and setter.
- A subobject added with `AddReplicatedSubObject` replicates only when `bReplicateUsingRegisteredSubObjectList`
  is true on its Actor or component. Its default comes from `net.SubObjects.DefaultUseSubObjectReplicationList`,
  which is off (`ActorComponent.cpp`).

## Collision and physics

- An overlap event needs `SetGenerateOverlapEvents(true)` on **both** components and a response other than
  Ignore (`Actor.h`, note on `NotifyActorBeginOverlap`).
- A hit event from a simulating body needs `SetNotifyRigidBodyCollision(true)` and a Block response on both
  components (`PrimitiveComponent.h`).
- `SetCollisionProfileName` replaces the whole response container. Call it first, then apply per-channel
  overrides.
- Do not move a physics body by calling `SetPhysicsLinearVelocity` every frame: it overwrites the solver's
  velocity and fights contacts. Use `AddForce` or `AddImpulse`. Fast bodies need `SetUseCCD(true)`.

## Build pitfalls (check every changed line before reporting)

- No local variable may shadow a member or a global (C4458 / C4459).
- A UMG widget type used in a `.cpp` needs its own header included there (forward declaration is not enough).
- `GetLifetimeReplicatedProps` needs `#include "Net/UnrealNetwork.h"` and the same parameter name as the
  declaration.
- `TestTrue`, `TestFalse`, `TestNotNull` take two arguments: (description, value).
- Before including an engine header, check the path exists under `{{UE_ROOT}}/Engine/Source` for this
  engine version; never guess a path from another version (C1083).
- Never bind a `TObjectPtr<T>` value (including functions returning one, such as `GetPawn()`) to `auto*` or
  `const auto*` (C3535 / C2440). Use `.Get()` or spell out `T*` / `const T*`, and compare raw pointer types.
- Do not iterate a braced list directly (`for (auto X : {A, B})`). Declare a typed C array or `TArray<T>`
  first; an `int32` loop variable does not fix the initializer-list deduction failure (C3535).
- Unity builds merge several `.cpp` files. File-scope helpers (anonymous namespaces included) need
  file-unique names; generic names such as `Directions`, `Inside`, `Session` collide.
