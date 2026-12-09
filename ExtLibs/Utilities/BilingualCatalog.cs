using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Newtonsoft.Json;

namespace MissionPlanner.Utilities
{
    /// <summary>Offline presentation strings; parameter IDs and values stay unchanged.</summary>
    public static class BilingualCatalog
    {
        private static readonly ConcurrentDictionary<string, Dictionary<string, string>> Catalogs =
            new ConcurrentDictionary<string, Dictionary<string, string>>();
        public static string Language
        {
            get
            {
                var name = CultureInfo.CurrentUICulture.Name;
                if (name == "zh-CN" || name == "zh-SG" || name == "zh-Hans") return "zh-Hans";
                if (name.StartsWith("ru", StringComparison.OrdinalIgnoreCase)) return "ru-RU";
                if (name.StartsWith("uk", StringComparison.OrdinalIgnoreCase)) return "uk";
                return "";
            }
        }
        public static bool Enabled { get { return Language.Length > 0; } }
        private static Dictionary<string, string> Load(string language)
        {
            using (var stream = typeof(BilingualCatalog).Assembly.GetManifestResourceStream(
                "MissionPlanner.Localization." + language + ".json"))
            {
                if (stream == null) return new Dictionary<string, string>();
                using (var reader = new StreamReader(stream))
                    return JsonConvert.DeserializeObject<Dictionary<string, string>>(reader.ReadToEnd())
                           ?? new Dictionary<string, string>();
            }
        }
        public static string Translate(string english, bool paragraph = false)
        {
            if (string.IsNullOrWhiteSpace(english) || !Enabled) return english;
            string local;
            var catalog = Catalogs.GetOrAdd(Language, Load);
            if (!catalog.TryGetValue(english, out local))
            {
                var suffix = System.Text.RegularExpressions.Regex.Match(english, @"^(.*?)( \([^()]*\))$");
                if (!suffix.Success || !catalog.TryGetValue(suffix.Groups[1].Value, out local)) return english;
                local += suffix.Groups[2].Value;
            }
            if (string.IsNullOrWhiteSpace(local) || local == english) return english;
            return local + (paragraph ? "\n\n" : " / ") + english;
        }
        public static string LocalText(string english)
        {
            if (string.IsNullOrWhiteSpace(english) || !Enabled) return english;
            string local;
            return Catalogs.GetOrAdd(Language, Load).TryGetValue(english, out local) ? local : english;
        }
    }
}
