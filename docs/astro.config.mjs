import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import starlightLlmsTxt from "starlight-llms-txt";

export default defineConfig({
  site: "https://cmendezs.github.io",
  base: "/mcp-fawtara-om/",
  integrations: [
    starlight({
      title: "mcp-fawtara-om",
      description: "MCP server for Oman Fawtara e-invoicing (PINT OM): build, validate and parse invoices offline",
      customCss: ["./src/styles/docs-theme.css"],
      social: [
        { icon: "github", label: "GitHub", href: "https://github.com/cmendezs/mcp-fawtara-om" },
      ],
      sidebar: [
        { label: "Overview", link: "/" },
        { label: "Tools", link: "/tools/" },
        { label: "Changelog", link: "/changelog/" },
        { label: "Contributing", link: "/contributing/" },
        { label: "Security", link: "/security/" },
        { label: "Code of Conduct", link: "/code-of-conduct/" },
      ],
      plugins: [
        starlightLlmsTxt({
          projectName: "mcp-fawtara-om",
          description: "MCP server for Oman Fawtara e-invoicing (PINT OM): build, validate and parse invoices offline",
          customSets: [
            {
              label: "Key links",
              description: "PyPI and MCP registry entries",
              links: ["https://pypi.org/project/mcp-fawtara-om/", "https://registry.modelcontextprotocol.io/v0/servers?search=mcp-fawtara-om"],
            },
          ],
        }),
      ],
    }),
  ],
});
