import { expect } from "@open-wc/testing";

import { Application } from "../application";

describe("Application", () => {
  it("can load site configuration", async () => {
    const app = new Application();
    document.body.innerHTML = `
      <script type="application/json" id="site-config">
        {"debug": true}
      </script>
    `;
    const config = app.load_config();
    expect(config.webpack_public_path).to.be.undefined;
    expect(config.debug).to.be.true;
    expect(window.__webpack_public_path).to.be.undefined;
  });
});
