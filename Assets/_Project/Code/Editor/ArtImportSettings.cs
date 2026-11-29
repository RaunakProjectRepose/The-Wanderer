using UnityEditor;
using UnityEngine;

namespace Wanderer.Editor
{
    /// <summary>
    /// Applies pixel-art import settings to textures under Assets/_Project/Art
    /// the first time they are imported, so blocks, icons and UI stay crisp.
    /// Settings changed by hand in the Inspector afterwards are kept.
    /// </summary>
    public class ArtImportSettings : AssetPostprocessor
    {
        private const string ArtRoot = "Assets/_Project/Art/";

        private void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(ArtRoot) || !assetImporter.importSettingsMissing)
            {
                return;
            }

            var importer = (TextureImporter)assetImporter;
            importer.filterMode = FilterMode.Point;
            importer.textureCompression = TextureImporterCompression.Uncompressed;
            importer.mipmapEnabled = false;
            importer.alphaIsTransparency = true;

            if (assetPath.Contains("/Textures/"))
            {
                // Block textures and the atlas are sampled by the chunk mesh material.
                importer.textureType = TextureImporterType.Default;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.sRGBTexture = true;
                return;
            }

            // Icons and UI frames are sprites.
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100f;

            if (assetPath.Contains("/UI/"))
            {
                // 9-slice borders (left, bottom, right, top) for scalable frames.
                var settings = new TextureImporterSettings();
                importer.ReadTextureSettings(settings);
                settings.spriteBorder = GetBorder(System.IO.Path.GetFileNameWithoutExtension(assetPath));
                importer.SetTextureSettings(settings);
            }
        }

        private static Vector4 GetBorder(string fileName)
        {
            if (fileName.StartsWith("panel")) return new Vector4(16, 16, 16, 16);
            if (fileName.StartsWith("slot")) return new Vector4(10, 10, 10, 10);
            if (fileName.StartsWith("button")) return new Vector4(12, 12, 12, 12);
            if (fileName.StartsWith("tooltip")) return new Vector4(8, 8, 8, 8);
            if (fileName.StartsWith("bar_")) return new Vector4(6, 4, 6, 4);
            return Vector4.zero;
        }
    }
}
