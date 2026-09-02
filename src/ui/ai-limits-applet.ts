import type { ProviderStatus, StatusPayload } from "../status/models.ts";
import { openConfigFile } from "../status/command.ts";
import { loadStatus } from "../status/load.ts";
import { formatReset, formatTimestamp, panelSummary, percent } from "./format.ts";

const Applet = imports.ui.applet;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Mainloop = imports.mainloop;
const PopupMenu = imports.ui.popupMenu;
const St = imports.gi.St;

const REFRESH_SECONDS = 300;

interface AppletMetadata {
  readonly path: string;
  readonly uuid: string;
}

class AiLimitsApplet extends Applet.Applet {
  private readonly box = new St.BoxLayout({ style_class: "ai-limits-panel" });
  private readonly command: string;
  private readonly menu: CinnamonApplet.AppletPopupMenu;
  private readonly menuManager: CinnamonPopup.PopupMenuManager;
  private readonly providerIcons: ReadonlyMap<ProviderStatus["provider"], string>;
  private refreshRequest = 0;
  private refreshTimer: number | undefined;

  constructor(
    metadata: AppletMetadata,
    orientation: string,
    panelHeight: number,
    instanceId: number,
  ) {
    super(orientation, panelHeight, instanceId);
    this.command = GLib.build_filenamev([metadata.path, "runtime", "bin", "ai-limits"]);
    this.providerIcons = new Map([
      ["codex", GLib.build_filenamev([metadata.path, "openai.svg"])],
      ["claude", GLib.build_filenamev([metadata.path, "claude.svg"])],
    ]);

    this.set_applet_tooltip("AI Limits");
    this.actor.add(this.box, { y_align: St.Align.MIDDLE, y_fill: false });
    this.setPanelMessage("AI --");

    this.menuManager = new PopupMenu.PopupMenuManager(this);
    this.menu = new Applet.AppletPopupMenu(this, orientation);
    this.menuManager.addMenu(this.menu);
    this.setMenuMessage("Loading...");

    void this.refresh();
    this.refreshTimer = Mainloop.timeout_add_seconds(REFRESH_SECONDS, () => {
      void this.refresh();
      return true;
    });
  }

  override on_applet_clicked(): void {
    this.menu.toggle();
  }

  override on_applet_removed_from_panel(): void {
    if (this.refreshTimer !== undefined) Mainloop.source_remove(this.refreshTimer);
    this.refreshTimer = undefined;
    this.menu.destroy();
    this.menuManager.destroy();
  }

  private async refresh(): Promise<void> {
    const request = ++this.refreshRequest;
    const result = await loadStatus(this.command);
    if (request !== this.refreshRequest) return;

    result.match({
      ok: (payload) => this.render(payload),
      err: (error) => this.showError(error.message),
    });
  }

  private render(payload: StatusPayload): void {
    this.renderPanel(payload.providers);
    this.set_applet_tooltip(`AI Limits updated ${formatTimestamp(payload.updated_at)}`);
    this.renderMenu(payload);
  }

  private renderPanel(providers: readonly ProviderStatus[]): void {
    const availableProviders = providers.filter((provider) => provider.ok);
    if (availableProviders.length === 0) {
      this.setPanelMessage("AI --");
      return;
    }

    this.box.destroy_all_children();
    for (const [index, provider] of availableProviders.entries()) {
      if (index > 0) {
        this.box.add_child(new St.Label({ text: " ", style_class: "ai-limits-gap" }));
      }

      const providerBox = new St.BoxLayout({ style_class: "ai-limits-provider" });
      const iconPath = this.providerIcons.get(provider.provider);
      if (iconPath !== undefined) {
        providerBox.add_child(
          new St.Icon({
            gicon: Gio.icon_new_for_string(iconPath),
            icon_size: 16,
            style_class: "ai-limits-provider-icon",
          }),
        );
      }
      providerBox.add_child(
        new St.Label({
          text: panelSummary(provider),
          style_class: "ai-limits-provider-label",
        }),
      );
      this.box.add_child(providerBox);
    }
  }

  private renderMenu(payload: StatusPayload): void {
    this.menu.removeAll();
    for (const [index, provider] of payload.providers.entries()) {
      if (index > 0) this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
      this.menu.addMenuItem(this.item(providerHeading(provider)));
      if (!provider.ok) this.menu.addMenuItem(this.item(`Error: ${provider.error}`));
      for (const window of provider.windows) {
        this.menu.addMenuItem(
          this.item(
            `  ${window.label}: ${percent(window.used_percent)} resets ${formatReset(window)}`,
          ),
        );
      }
    }
    this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    this.menu.addMenuItem(this.item(`Updated: ${formatTimestamp(payload.updated_at)}`));
    this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
    this.menu.addMenuItem(
      this.actionItem("Open account config", () => {
        void this.openConfig();
      }),
    );
  }

  private item(label: string): CinnamonPopup.PopupMenuItem {
    return new PopupMenu.PopupMenuItem(label, { reactive: false });
  }

  private actionItem(label: string, action: () => void): CinnamonPopup.PopupMenuItem {
    const item = new PopupMenu.PopupMenuItem(label);
    item.connect("activate", action);
    return item;
  }

  private async openConfig(): Promise<void> {
    const result = await openConfigFile(this.command);
    if (result.isErr()) this.set_applet_tooltip(result.error.message);
  }

  private setPanelMessage(message: string): void {
    this.box.destroy_all_children();
    this.box.add_child(new St.Label({ text: message, style_class: "ai-limits-provider-label" }));
  }

  private setMenuMessage(message: string): void {
    this.menu.removeAll();
    this.menu.addMenuItem(this.item(message));
  }

  private showError(message: string): void {
    this.setPanelMessage("AI !");
    this.set_applet_tooltip(message);
    this.setMenuMessage(message);
  }
}

function providerHeading(provider: ProviderStatus): string {
  return provider.email === null ? provider.name : `${provider.name} · ${provider.email}`;
}

export function main(
  metadata: AppletMetadata,
  orientation: string,
  panelHeight: number,
  instanceId: number,
) {
  return new AiLimitsApplet(metadata, orientation, panelHeight, instanceId);
}
