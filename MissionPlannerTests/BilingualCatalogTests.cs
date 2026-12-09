using System.Globalization;
using System.Threading;
using Microsoft.VisualStudio.TestTools.UnitTesting;
using MissionPlanner.Utilities;

namespace MissionPlannerTests
{
    [TestClass]
    public class BilingualCatalogTests
    {
        [TestMethod]
        public void LanguageChangesDoNotLeakCachedTranslations()
        {
            var previous = Thread.CurrentThread.CurrentUICulture;
            try
            {
                Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("zh-Hans");
                Assert.AreEqual("航点 / Waypoint", BilingualCatalog.Translate("Waypoint"));
                Assert.AreEqual("航点 (m) / Waypoint (m)", BilingualCatalog.Translate("Waypoint (m)"));
                Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("ru-RU");
                var russian = BilingualCatalog.Translate("Waypoint");
                Assert.IsTrue(russian.EndsWith(" / Waypoint"));
                Assert.IsFalse(russian.Contains("航点"));
                Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("uk");
                Assert.IsTrue(BilingualCatalog.Translate("Waypoint").EndsWith(" / Waypoint"));
                Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("en-US");
                Assert.AreEqual("Waypoint", BilingualCatalog.Translate("Waypoint"));
            }
            finally { Thread.CurrentThread.CurrentUICulture = previous; }
        }

        [TestMethod]
        public void TechnicalIdentifiersValuesAndBilingualStringsStayStable()
        {
            var previous = Thread.CurrentThread.CurrentUICulture;
            try
            {
                Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("zh-Hans");
                foreach (var value in new[] { "ATC_RAT_RLL_P", "0.125", "-35 35", "COM7", "航点 / Waypoint" })
                    Assert.AreEqual(value, BilingualCatalog.Translate(value));
                Assert.AreEqual("航点\n\nWaypoint", BilingualCatalog.Translate("Waypoint", true));
            }
            finally { Thread.CurrentThread.CurrentUICulture = previous; }
        }
    }
}
