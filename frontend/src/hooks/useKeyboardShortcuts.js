import { useEffect } from 'react'

export function useKeyboardShortcuts({
  onSend,
  onFocusInput,
  onClear,
  inputRef
}) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Cmd/Ctrl + K - Focus input
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault()
        if (onFocusInput && inputRef?.current) {
          inputRef.current.focus()
        }
      }

      // Cmd/Ctrl + Enter - Send message (if input is focused)
      if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
        if (document.activeElement === inputRef?.current) {
          e.preventDefault()
          if (onSend && inputRef.current.value.trim()) {
            onSend(inputRef.current.value)
            inputRef.current.value = ''
          }
        }
      }

      // Esc - Clear input
      if (e.key === 'Escape') {
        if (document.activeElement === inputRef?.current) {
          e.preventDefault()
          if (inputRef.current) {
            inputRef.current.value = ''
            inputRef.current.blur()
          }
        }
      }

      // Cmd/Ctrl + / - Show shortcuts help
      if ((e.metaKey || e.ctrlKey) && e.key === '/') {
        e.preventDefault()
        alert(`Keyboard Shortcuts:
• Cmd/Ctrl + K: Focus input
• Cmd/Ctrl + Enter: Send message
• Esc: Clear input
• Cmd/Ctrl + /: Show this help`)
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [onSend, onFocusInput, onClear, inputRef])
}

