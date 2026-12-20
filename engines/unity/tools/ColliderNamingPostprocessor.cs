// Kit file: engines/unity/tools/ColliderNamingPostprocessor.cs
// Install: copy to Assets/Editor/Kit/ (an Editor folder, so it never ships in a player build).
// Status: written against the documented AssetPostprocessor / ModelImporter API; not yet compiled
// in a real Unity 6.3 project (see engines/unity/import.md, "미확인").
//
// Contract with the Blender export rules (engines/unity/blender-export.md):
//  * A mesh object named "<part>_Collider" or "<part>_Collider_NN" (NN = 01, 02, ...) is collision only.
//    On import it becomes a convex MeshCollider on that same child transform, and its MeshRenderer
//    and MeshFilter are removed, so it never renders.
//  * Convex MeshColliders are limited to 255 triangles by PhysX; a bigger collider mesh is logged
//    as an error with the asset path so the modeler simplifies it.
//  * Empties named "SOCKET_<Name>" are attachment points. They survive only with Preserve Hierarchy,
//    so models under the art folder get Preserve Hierarchy on first import.

using UnityEditor;
using UnityEngine;

namespace Kit.EditorTools
{
    public class ColliderNamingPostprocessor : AssetPostprocessor
    {
        // Only models under this folder follow the kit convention. Change it if the project puts
        // imported art elsewhere (keep it identical to the folder named in import.md).
        const string ArtRoot = "Assets/Art/";
        const string ColliderToken = "_Collider";
        const int ConvexTriangleLimit = 255;

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(ArtRoot)) return;
            // Defaults only on the first import, so a deliberate later change in the Inspector stays.
            if (!assetImporter.importSettingsMissing) return;
            var importer = (ModelImporter)assetImporter;
            importer.preserveHierarchy = true;  // keeps SOCKET_ empties and collider children
        }

        void OnPostprocessModel(GameObject root)
        {
            if (!assetPath.StartsWith(ArtRoot)) return;
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (!IsColliderName(t.name)) continue;
                var filter = t.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null)
                {
                    Debug.LogError($"[Kit] {assetPath}: '{t.name}' is named as a collider but has no mesh.");
                    continue;
                }
                var mesh = filter.sharedMesh;
                int triangles = mesh.triangles.Length / 3;
                if (triangles > ConvexTriangleLimit)
                    Debug.LogError($"[Kit] {assetPath}: collider '{t.name}' has {triangles} triangles; " +
                                   $"convex colliders allow {ConvexTriangleLimit}. Simplify it in Blender.");

                var collider = t.gameObject.AddComponent<MeshCollider>();
                collider.sharedMesh = mesh;
                collider.convex = true;

                var renderer = t.GetComponent<MeshRenderer>();
                if (renderer != null) Object.DestroyImmediate(renderer);
                Object.DestroyImmediate(filter);
            }
        }

        static bool IsColliderName(string name)
        {
            if (name.EndsWith(ColliderToken)) return true;
            int i = name.LastIndexOf(ColliderToken + "_", System.StringComparison.Ordinal);
            if (i < 0) return false;
            string suffix = name.Substring(i + ColliderToken.Length + 1);
            return suffix.Length == 2 && char.IsDigit(suffix[0]) && char.IsDigit(suffix[1]);
        }
    }
}
