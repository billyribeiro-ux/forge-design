import "./lib/fonts.css";
import { mount, unmount } from "svelte";
import App from "./App.svelte";

const target = document.getElementById("app");
if (!target) {
  throw new Error("Missing #app mount target");
}

const app = mount(App, { target });

const unmountBtn = document.getElementById("v2-harness-unmount");
if (unmountBtn) {
  unmountBtn.addEventListener(
    "click",
    () => {
      void unmount(app);
    },
    { once: true },
  );
}
