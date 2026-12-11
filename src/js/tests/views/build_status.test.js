import { expect } from "@open-wc/testing";

import { updateStatusIcon } from "../../build/status";

describe("Build status icon", () => {
  it("shows the build state", () => {
    const icon = document.createElement("i");
    icon.className = "ui icon grey loading fa-spinner-third";

    updateStatusIcon(icon, { state: { code: "building" }, success: false });
    expect(icon.classList.contains("fa-spinner-third")).to.be.true;

    updateStatusIcon(icon, { state: { code: "finished" }, success: true });
    expect(icon.className).to.equal("ui icon green fa-check");

    updateStatusIcon(icon, { state: { code: "finished" }, success: false });
    expect(icon.className).to.equal("ui icon red fa-xmark");
  });
});
