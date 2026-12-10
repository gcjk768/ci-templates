import { expect, test } from "vitest";
import { sum } from "../src/sum.js";

test("sum adds two numbers", () => {
  expect(sum(2, 3)).toBe(5);
});
