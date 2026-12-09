using System;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using Microsoft.VisualStudio.TestTools.UnitTesting;
using MissionPlanner.GCSViews;
using MissionPlanner.GCSViews.ConfigurationView;
using MissionPlanner.Utilities;
using MissionPlanner.Controls;
using System.Collections.Generic;
using System.Linq;
using GMap.NET.MapProviders;

namespace MissionPlannerTests
{
    [TestClass]
    [DoNotParallelize]
    public class LocalizationRenderingTests
    {
        [DataTestMethod]
        [DataRow("zh-Hans")]
        [DataRow("ru-RU")]
        [DataRow("uk")]
        public void PriorityViewsRenderAndRetainMissionIdentifiers(string language)
        {
            Exception failure = null;
            var thread = new Thread(() =>
            {
                var previousMap = Settings.Instance["MapType"];
                var previousMapMigration = Settings.Instance["BingSatelliteDefaultApplied"];
                CustomMessageBox.ShowDelegate messages = (text, caption, buttons, icon, yes, no) =>
                {
                    Console.WriteLine("Rendering initialization: " + caption + ": " + text);
                    return CustomMessageBox.DialogResult.OK;
                };
                CustomMessageBox.ShowEvent += messages;
                try
                {
                    Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo(language);
                    Settings.config.Remove("BingSatelliteDefaultApplied");
                    Settings.Instance["MapType"] = language == "zh-Hans" ? "谷歌中国卫星地图" :
                        language == "ru-RU" ? "GoogleSatelliteMap" : null;
                    var output = Environment.GetEnvironmentVariable("MP_LOCALIZATION_SCREENSHOTS");
                    if (string.IsNullOrEmpty(output)) output = Path.Combine(Path.GetTempPath(), "MissionPlanner-localization-preview");
                    Directory.CreateDirectory(output);
                    using (var planner = new FlightPlanner())
                    using (var form = new Form { ClientSize = new Size(1280, 900) })
                    {
                        Assert.AreEqual(BingSatelliteMapProvider.Instance.Id, planner.MainMap.MapProvider.Id,
                            "Fresh settings and the previous Google defaults must use Bing satellite");
                        var refreshMap = typeof(FlightPlanner).GetMethod("updateMapType", BindingFlags.Instance | BindingFlags.NonPublic);
                        Settings.Instance["MapType"] = GMapProviders.OpenStreetMap.Name;
                        refreshMap.Invoke(planner, new object[] { null, null });
                        Assert.AreEqual(GMapProviders.OpenStreetMap.Id, planner.MainMap.MapProvider.Id,
                            "Manual map selections must survive subsequent startup refreshes");
                        Settings.Instance["MapType"] = "removed-map-provider";
                        refreshMap.Invoke(planner, new object[] { null, null });
                        Assert.AreEqual(BingSatelliteMapProvider.Instance.Id, planner.MainMap.MapProvider.Id);
                        form.Controls.Add(planner);
                        planner.Dock = DockStyle.Fill;
                        form.CreateControl();
                        planner.CreateControl();
                        form.ShowInTaskbar = false;
                        form.StartPosition = FormStartPosition.Manual;
                        form.Location = new Point(-16000, 0);
                        form.Show();
                        Application.DoEvents();
                        form.PerformLayout();
                        Assert.IsTrue(planner.Commands.Columns[0].Name.Length > 0);
                        Assert.IsTrue(planner.Commands.Height >= 60, "Mission grid must retain usable height");
                        var commandColumn = (DataGridViewComboBoxColumn)planner.Commands.Columns["Command"];
                        var choices = (List<KeyValuePair<string, string>>)commandColumn.DataSource;
                        var capture = choices.Single(item => item.Key == "IMAGE_STOP_CAPTURE");
                        Assert.IsTrue(capture.Value.EndsWith(" / IMAGE_STOP_CAPTURE"));
                        Assert.AreEqual("Key", commandColumn.ValueMember);
                        Assert.AreEqual("Value", commandColumn.DisplayMember);
                        planner.quickadd = true;
                        int row = planner.Commands.Rows.Add();
                        planner.Commands.Rows[row].Cells[commandColumn.Index].Value = "WAYPOINT";
                        planner.Commands.CurrentCell = planner.Commands.Rows[row].Cells[commandColumn.Index];
                        Assert.IsTrue(planner.Commands.BeginEdit(false));
                        var editor = (ComboBox)planner.Commands.EditingControl;
                        Assert.IsTrue(editor.ItemHeight >= editor.Font.Height + 4,
                            "Command rows must leave space around localized glyphs");
                        Assert.AreEqual(16, editor.MaxDropDownItems);
                        editor.SelectedValue = "IMAGE_STOP_CAPTURE";
                        Assert.AreEqual(capture.Value, editor.Text);
                        typeof(FlightPlanner).GetMethod("Commands_SelectionChangeCommitted", BindingFlags.Instance | BindingFlags.NonPublic)
                            .Invoke(planner, new object[] { editor, EventArgs.Empty });
                        Assert.AreEqual((ushort)MAVLink.MAV_CMD.IMAGE_STOP_CAPTURE,
                            Convert.ToUInt16(planner.Commands.Rows[row].Cells[commandColumn.Index].Tag));
                        planner.Commands.CommitEdit(DataGridViewDataErrorContexts.Commit);
                        planner.Commands.EndEdit();
                        Assert.AreEqual("IMAGE_STOP_CAPTURE", planner.Commands.Rows[row].Cells[commandColumn.Index].Value);
                        Save(planner, Path.Combine(output, "plan-" + language + ".png"));
                    }
                    using (var owner = new Form { ClientSize = new Size(700, 700) })
                    using (var menu = new ContextMenuStrip())
                    {
                        owner.ContextMenuStrip = menu;
                        BilingualLayout.Apply(owner);
                        BilingualLayout.Apply(menu);
                        var plugin = new ToolStripMenuItem("Share to API");
                        menu.Items.Add(plugin);
                        Assert.AreEqual(BilingualCatalog.Translate("Share to API"), plugin.Text);
                        var nested = new ToolStripMenuItem("CAN Log Extract");
                        plugin.DropDownItems.Add(nested);
                        Assert.AreEqual(BilingualCatalog.Translate("CAN Log Extract"), nested.Text);
                        Assert.AreEqual(nested.Text, nested.ToolTipText);
                    }
                    using (var parameters = new ConfigRawParams())
                    using (var form = new Form { ClientSize = new Size(1280, 900) })
                    {
                        form.Controls.Add(parameters);
                        parameters.Dock = DockStyle.Fill;
                        form.CreateControl();
                        parameters.CreateControl();
                        form.ShowInTaskbar = false;
                        form.StartPosition = FormStartPosition.Manual;
                        form.Location = new Point(-16000, 0);
                        form.Show();
                        Application.DoEvents();
                        form.PerformLayout();
                        var grid = (DataGridView)typeof(ConfigRawParams).GetField("Params", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(parameters);
                        Assert.IsTrue(grid.Columns["Desc"].MinimumWidth >= 320);
                        Save(parameters, Path.Combine(output, "parameters-" + language + ".png"));
                    }
                }
                catch (Exception error) { failure = error; }
                finally
                {
                    CustomMessageBox.ShowEvent -= messages;
                    if (previousMap == null) Settings.config.Remove("MapType");
                    else Settings.Instance["MapType"] = previousMap;
                    if (previousMapMigration == null) Settings.config.Remove("BingSatelliteDefaultApplied");
                    else Settings.Instance["BingSatelliteDefaultApplied"] = previousMapMigration;
                }
            });
            thread.SetApartmentState(ApartmentState.STA);
            thread.Start();
            if (!thread.Join(TimeSpan.FromSeconds(45))) Assert.Fail("Rendering timed out");
            if (failure != null) System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(failure).Throw();
        }

        private static void Save(Control control, string path)
        {
            using (var bitmap = new Bitmap(control.Width, control.Height))
            {
                control.DrawToBitmap(bitmap, control.ClientRectangle);
                var colours = new System.Collections.Generic.HashSet<int>();
                for (int x = 20; x < bitmap.Width; x += 40)
                    for (int y = 20; y < bitmap.Height; y += 40) colours.Add(bitmap.GetPixel(x, y).ToArgb());
                Assert.IsTrue(colours.Count > 3, "Render must contain visible UI, not a blank surface");
                bitmap.Save(path, System.Drawing.Imaging.ImageFormat.Png);
            }
        }
    }
}
