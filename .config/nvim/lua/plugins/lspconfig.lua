return {
  "neovim/nvim-lspconfig",
  opts = {
    servers = {
      clangd = {
        cmd = {
          "clangd",
          -- Without this clangd never learns the aarch64 GCC's built-in include
          -- paths, so every <cstdint> etc. fails to resolve and half the file
          -- turns into "unknown type" noise.
          "--query-driver=**/aarch64-appear-linux-*",
          -- Cross-file go-to-definition / references need the whole compile
          -- database indexed. The default priority is idle-only, which on a
          -- 5000-TU repo never finishes; "normal" actually completes.
          "--background-index",
          "--background-index-priority=normal",
          "--clang-tidy",
          -- Headers resolve into the bitbake workdir, so clangd's auto-inserted
          -- #include lines would be wrong paths. Never insert them.
          "--header-insertion=never",
          "--completion-style=detailed",
          "--all-scopes-completion",
          "--pch-storage=memory",
          "-j=8",
        },
        autostart = true,
      },
    },
  },
}
