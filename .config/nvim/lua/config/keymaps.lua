local Terminal = require("toggleterm.terminal").Terminal

local python = Terminal:new({
  direction = "horizontal",
  close_on_exit = false,
  hidden = true,
})

vim.keymap.set("n", "<leader>r", function()
  python:toggle()
  python:send("python3 " .. vim.fn.expand("%") .. "\n")
end, { desc = "Run current Python file" })
