using System.Collections.Generic;
using System.IO;
using NUnit.Framework;
using UnityEngine;

namespace Wanderer.Tests
{
    /// <summary>
    /// Sanity checks for the generated block atlas map (Tools/ArtGen).
    /// </summary>
    public class BlockAtlasTests
    {
        private const string AtlasJsonPath = "Assets/_Project/Art/Textures/Atlas/blocks_atlas.json";

        [System.Serializable]
        private class AtlasHeader
        {
            public int tileSize;
            public int columns;
        }

        [Test]
        public void AtlasMap_Exists()
        {
            Assert.That(File.Exists(AtlasJsonPath), Is.True, $"Missing {AtlasJsonPath}. Run Tools/ArtGen/generate_art.py.");
        }

        [Test]
        public void AtlasMap_HasValidSize()
        {
            var header = JsonUtility.FromJson<AtlasHeader>(File.ReadAllText(AtlasJsonPath));
            Assert.That(header.tileSize, Is.EqualTo(16));
            Assert.That(header.columns, Is.GreaterThan(0));
        }

        [Test]
        public void AtlasMap_TileIndicesAreUniqueAndInRange()
        {
            string json = File.ReadAllText(AtlasJsonPath);
            var header = JsonUtility.FromJson<AtlasHeader>(json);
            int maxTiles = header.columns * header.columns;

            // JsonUtility can't read dictionaries, so read "name": index pairs from the tiles block.
            int start = json.IndexOf("\"tiles\"");
            Assert.That(start, Is.GreaterThanOrEqualTo(0));
            string tiles = json.Substring(json.IndexOf('{', start) + 1);
            tiles = tiles.Substring(0, tiles.IndexOf('}'));

            var seen = new HashSet<int>();
            foreach (string entry in tiles.Split(','))
            {
                string[] parts = entry.Split(':');
                Assert.That(parts.Length, Is.EqualTo(2), $"Bad entry: {entry}");
                int index = int.Parse(parts[1].Trim());
                Assert.That(index, Is.InRange(0, maxTiles - 1));
                Assert.That(seen.Add(index), Is.True, $"Duplicate tile index {index}");
            }

            Assert.That(seen.Count, Is.GreaterThan(0));
        }
    }
}
