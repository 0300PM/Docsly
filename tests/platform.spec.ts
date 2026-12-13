import { describe, expect, it } from 'vitest'
import { createDebouncer } from '@/lib/storage'
import { isCollectionKey } from '@/domain/models'
import { slugify, withSlashTrimmed } from '@/domain/collections'
import { focusableIn, isTypingTarget, trapTab } from '@/lib/a11y'
import { money, passwordStrength } from '@/domain/metrics'

describe('debouncer', () => {
  it('runs the latest scheduled work once flushed', () => {
    const flushed: string[] = []
    const debouncer = createDebouncer(10)
    debouncer.schedule('store', () => flushed.push('a'))
    debouncer.schedule('store', () => flushed.push('b'))
    debouncer.flush('store', () => flushed.push('c'))
    expect(flushed).toEqual(['c'])
    expect(debouncer.size).toBe(0)
  })

  it('drops scheduled work after cancelAll', () => {
    const flushed: string[] = []
    const debouncer = createDebouncer(10)
    debouncer.schedule('store', () => flushed.push('a'))
    debouncer.cancelAll()
    debouncer.flush('store', () => flushed.push('b'))
    expect(flushed).toEqual(['b'])
  })
})

describe('collection keys', () => {
  it('accepts known keys only', () => {
    expect(isCollectionKey('notes')).toBe(true)
    expect(isCollectionKey('invoices')).toBe(false)
  })
})

describe('slug helpers', () => {
  it('normalises urls and slugs', () => {
    expect(withSlashTrimmed('http://localhost:8000/')).toBe('http://localhost:8000')
    expect(slugify('Notatka o WCAG 2.1 AA')).toBe('notatka-o-wcag-2-1-aa')
  })
})

describe('a11y helpers', () => {
  it('detects typing targets', () => {
    const input = document.createElement('input')
    const button = document.createElement('button')
    expect(isTypingTarget(input)).toBe(true)
    expect(isTypingTarget(button)).toBe(false)
    expect(isTypingTarget(null)).toBe(false)
  })

  const mount = (html: string) => {
    const root = document.createElement('div')
    root.innerHTML = html
    document.body.append(root)
    return root
  }

  const visible = (element: Element) =>
    Object.defineProperty(element, 'offsetParent', { value: document.body })

  it('collects focusable elements and skips disabled ones', () => {
    const root = mount(
      '<button>a</button><button disabled>b</button><a href="#main">c</a><span tabindex="-1">d</span>',
    )
    root.querySelectorAll('button, a').forEach(visible)
    expect(focusableIn(root).map((item) => item.textContent)).toEqual(['a', 'c'])
    root.remove()
  })

  it('wraps focus inside the trap', () => {
    const root = mount('<button>first</button><button>last</button>')
    const buttons = root.querySelectorAll('button')
    buttons.forEach(visible)
    buttons[1]?.focus()
    trapTab(new KeyboardEvent('keydown', { key: 'Tab' }), root)
    expect(document.activeElement?.textContent).toBe('first')
    root.remove()
  })
})

describe('formatters', () => {
  it('keeps money output stable across calls', () => {
    expect(money(1234.5, 'PLN', 'pl-PL')).toBe(money(1234.5, 'PLN', 'pl-PL'))
  })
})

describe('password strength', () => {
  it('classifies weak and strong secrets', () => {
    expect(passwordStrength('abc')).toBe('weak')
    expect(passwordStrength('Tr0ub4dor&3xKz')).toBe('strong')
  })
})
