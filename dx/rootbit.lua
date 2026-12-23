-- Neovim 0.11+. Load from init.lua after installing a trusted Rootbit CLI.
vim.filetype.add({ extension = { root = 'rootbit' } })
vim.lsp.config('rootbit', {
  cmd = { 'rootbit', 'lsp' },
  filetypes = { 'rootbit' },
  root_markers = { 'Rootbit.json', '.git' },
})
vim.lsp.enable('rootbit')
