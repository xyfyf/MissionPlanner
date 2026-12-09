using System;
using System.Drawing;
using System.Runtime.CompilerServices;
using System.Windows.Forms;
using MissionPlanner.Utilities;

namespace MissionPlanner.Controls
{
    /// <summary>Only captions are translated, never editable or bound data.</summary>
    public static class BilingualLayout
    {
        private static readonly ConditionalWeakTable<Control, object> Attached = new ConditionalWeakTable<Control, object>();
        private static readonly ConditionalWeakTable<ToolStripItem, object> MenuAttached = new ConditionalWeakTable<ToolStripItem, object>();
        private static readonly ToolTip FullText = new ToolTip { AutoPopDelay = 30000, InitialDelay = 500 };
        public static void ConfigureMissionCommandEditor(ComboBox editor)
        {
            if (!BilingualCatalog.Enabled) return;
            // The inherited monospace font has insufficient leading for CJK fallback glyphs.
            editor.Font = SystemFonts.MessageBoxFont;
            editor.DrawMode = DrawMode.OwnerDrawFixed;
            using (var graphics = editor.CreateGraphics())
                editor.ItemHeight = TextRenderer.MeasureText("航点 / Waypoint", editor.Font).Height +
                    Math.Max(4, (int)Math.Round(6 * graphics.DpiY / 96.0));
            editor.IntegralHeight = true;
            editor.MaxDropDownItems = 16;
            editor.DrawItem -= DrawMissionCommand;
            editor.DrawItem += DrawMissionCommand;
        }

        private static void DrawMissionCommand(object sender, DrawItemEventArgs e)
        {
            var editor = (ComboBox)sender;
            e.DrawBackground();
            if (e.Index >= 0 && e.Index < editor.Items.Count)
            {
                var bounds = e.Bounds;
                bounds.Inflate(-4, 0);
                TextRenderer.DrawText(e.Graphics, editor.GetItemText(editor.Items[e.Index]), editor.Font,
                    bounds, e.ForeColor, TextFormatFlags.Left | TextFormatFlags.VerticalCenter |
                    TextFormatFlags.SingleLine | TextFormatFlags.NoPrefix);
            }
            e.DrawFocusRectangle();
        }
        public static void Apply(Control root)
        {
            if (root == null || root.IsDisposed || !BilingualCatalog.Enabled) return;
            object marker;
            if (!Attached.TryGetValue(root, out marker))
            {
                Attached.Add(root, new object());
                root.ControlAdded += (s, e) => Apply(e.Control);
                root.ContextMenuStripChanged += (s, e) => AttachContext(root);
                var addedStrip = root as ToolStrip;
                if (addedStrip != null) addedStrip.ItemAdded += (s, e) => Menu(e.Item);
                var contextStrip = root as ContextMenuStrip;
                if (contextStrip != null) contextStrip.Opening += ContextOpening;
                if (IsCaption(root)) root.TextChanged += (s, e) => Caption(root);
            }
            if (IsCaption(root)) Caption(root);
            var strip = root as ToolStrip;
            if (strip != null) foreach (ToolStripItem item in strip.Items) Menu(item);
            AttachContext(root);
            var grid = root as DataGridView;
            if (grid != null)
            {
                grid.ColumnHeadersHeightSizeMode = DataGridViewColumnHeadersHeightSizeMode.AutoSize;
                grid.ColumnHeadersDefaultCellStyle.WrapMode = DataGridViewTriState.True;
                foreach (DataGridViewColumn column in grid.Columns)
                    column.HeaderText = BilingualCatalog.Translate(column.HeaderText);
            }
            foreach (Control child in root.Controls) Apply(child);
        }
        private static bool IsCaption(Control control)
        {
            return (control is Label && !(control is LinkLabel)) || control is ButtonBase ||
                   control is GroupBox || control is TabPage || control is Form;
        }
        private static void Caption(Control control)
        {
            if (control.IsDisposed || control.DataBindings.Count != 0) return;
            string value = BilingualCatalog.Translate(control.Text);
            if (value != control.Text) control.Text = value;
            if (string.IsNullOrEmpty(value)) return;
            FullText.SetToolTip(control, value);
            var label = control as Label;
            if (label != null && label.AutoSize && label.Parent != null)
            {
                int available = Math.Max(60, label.Parent.ClientSize.Width - label.Left - 8);
                foreach (Control sibling in label.Parent.Controls)
                    if (sibling != label && sibling.Left > label.Left &&
                        sibling.Top < label.Bottom && sibling.Bottom > label.Top)
                        available = Math.Min(available, sibling.Left - label.Left - 6);
                label.MaximumSize = new Size(Math.Max(40, available), 0);
            }
        }
        private static void Menu(ToolStripItem item)
        {
            object marker;
            if (!MenuAttached.TryGetValue(item, out marker))
            {
                MenuAttached.Add(item, new object());
                item.TextChanged += (s, e) => Menu(item);
                var addedMenu = item as ToolStripDropDownItem;
                if (addedMenu != null)
                {
                    addedMenu.DropDownOpening += (s, e) => Menu(item);
                    addedMenu.DropDown.ItemAdded += (s, e) => Menu(e.Item);
                }
            }
            var translated = BilingualCatalog.Translate(item.Text);
            if (item.Text != translated) item.Text = translated;
            item.ToolTipText = item.Text;
            item.AutoSize = true;
            var dropDown = item as ToolStripDropDownItem;
            if (dropDown != null) foreach (ToolStripItem child in dropDown.DropDownItems) Menu(child);
        }

        private static void AttachContext(Control root)
        {
            var context = root.ContextMenuStrip;
            if (context == null) return;
            context.Opening -= ContextOpening;
            context.Opening += ContextOpening;
            foreach (ToolStripItem item in context.Items) Menu(item);
        }

        private static void ContextOpening(object sender, System.ComponentModel.CancelEventArgs e)
        {
            foreach (ToolStripItem item in ((ContextMenuStrip)sender).Items) Menu(item);
        }
    }
}
