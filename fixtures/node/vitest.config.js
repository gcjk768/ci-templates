import { defineConfig } from "vitest/config";

// The .node-test job reads junit.xml and coverage/cobertura-coverage.xml.
export default defineConfig({
  test: {
    reporters: ["default", "junit"],
    outputFile: { junit: "junit.xml" },
    coverage: {
      include: ["src/**"],
      reporter: ["text", "cobertura"],
    },
  },
});
