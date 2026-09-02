declare namespace CinnamonSt {
  interface Actor {
    add_child(child: Actor): void;
    destroy_all_children(): void;
  }

  interface BoxLayoutOptions {
    style_class?: string;
  }

  interface LabelOptions {
    style_class?: string;
    text: string;
  }

  interface IconOptions {
    gicon: CinnamonGio.Icon;
    icon_size: number;
    style_class?: string;
  }

  class BoxLayout implements Actor {
    constructor(options: BoxLayoutOptions);
    add_child(child: Actor): void;
    destroy_all_children(): void;
  }

  class Label implements Actor {
    constructor(options: LabelOptions);
    add_child(child: Actor): void;
    destroy_all_children(): void;
  }

  class Icon implements Actor {
    constructor(options: IconOptions);
    add_child(child: Actor): void;
    destroy_all_children(): void;
  }

  const Align: {
    readonly MIDDLE: number;
  };
}

declare namespace CinnamonApplet {
  interface AppletActor {
    add(
      child: CinnamonSt.Actor,
      options: { readonly y_align: number; readonly y_fill: boolean },
    ): void;
  }

  class Applet {
    constructor(orientation: string, panelHeight: number, instanceId: number);
    readonly actor: AppletActor;
    set_applet_tooltip(text: string): void;
    on_applet_clicked(): void;
    on_applet_removed_from_panel(): void;
  }

  class AppletPopupMenu {
    constructor(launcher: Applet, orientation: string);
    addMenuItem(item: CinnamonPopup.PopupMenuItem | CinnamonPopup.PopupSeparatorMenuItem): void;
    removeAll(): void;
    toggle(): void;
    destroy(): void;
  }
}

declare namespace CinnamonPopup {
  interface MenuItemOptions {
    reactive?: boolean;
  }

  class PopupMenuManager {
    constructor(launcher: CinnamonApplet.Applet);
    addMenu(menu: CinnamonApplet.AppletPopupMenu): void;
    destroy(): void;
  }

  class PopupMenuItem {
    constructor(label: string, options?: MenuItemOptions);
    connect(signal: "activate", callback: () => void): number;
  }

  class PopupSeparatorMenuItem {
    constructor();
  }
}

declare namespace CinnamonGio {
  const SubprocessFlags: {
    readonly STDERR_PIPE: number;
    readonly STDOUT_PIPE: number;
  };

  interface AsyncResult {
    readonly __brand: "CinnamonAsyncResult";
  }

  interface Icon {
    readonly __brand: "CinnamonIcon";
  }

  interface File {
    get_uri(): string;
  }

  const File: {
    readonly new_for_path: (path: string) => File;
  };

  const AppInfo: {
    readonly launch_default_for_uri: (uri: string, context: null) => boolean;
  };

  interface Subprocess {
    get_successful(): boolean;
    communicate_utf8_async(
      stdin: null,
      cancellable: null,
      callback: (source: Subprocess, result: AsyncResult) => void,
    ): void;
    communicate_utf8_finish(result: AsyncResult): [boolean, string, string];
  }

  const Subprocess: {
    readonly new: (argv: string[], flags: number) => Subprocess;
  };

  function icon_new_for_string(path: string): Icon;
}

declare namespace CinnamonGLib {
  function build_filenamev(parts: readonly string[]): string;
}

declare namespace CinnamonMainloop {
  function timeout_add_seconds(seconds: number, callback: () => boolean): number;
  function source_remove(id: number): void;
}

declare const imports: {
  readonly gi: {
    readonly Gio: typeof CinnamonGio;
    readonly GLib: typeof CinnamonGLib;
    readonly St: typeof CinnamonSt;
  };
  readonly mainloop: typeof CinnamonMainloop;
  readonly ui: {
    readonly applet: typeof CinnamonApplet;
    readonly popupMenu: typeof CinnamonPopup;
  };
};
