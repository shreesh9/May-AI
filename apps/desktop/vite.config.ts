import path from "node:path";
import { defineConfig, Plugin } from "vite";
import react from "@vitejs/plugin-react";

function watchMayVrmPlugin(): Plugin {
  return {
    name: "watch-may-vrm",
    configureServer(server) {
      const vrmPath = path.resolve(__dirname, "public/models/may.vrm");
      server.watcher.add(vrmPath);
      server.watcher.on("change", (changed) => {
        if (path.resolve(changed) === vrmPath) {
          server.ws.send({ type: "custom", event: "may:vrm-updated", data: { ts: Date.now() } });
        }
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), watchMayVrmPlugin()],
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
    host: "127.0.0.1",
  },
});
