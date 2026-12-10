import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import Badge from '@/components/ui/Badge.vue'
import ProgressBar from '@/components/ui/ProgressBar.vue'
import StatCard from '@/components/ui/StatCard.vue'

describe('Badge', () => {
  it('renderuje etykę i podpowiedź', () => {
    const wrapper = mount(Badge, { props: { label: 'Nowe', hint: '3' } })
    expect(wrapper.text()).toContain('Nowe')
    expect(wrapper.text()).toContain('3')
  })
})

describe('ProgressBar', () => {
  it('ogranicza wartość do 100%', () => {
    const wrapper = mount(ProgressBar, { props: { value: 140, label: 'Postęp' } })
    const bar = wrapper.find('[role="progressbar"] > div')
    expect(bar.attributes('style')).toContain('width: 100%')
  })

  it('nie schodzi poniżej zera', () => {
    const wrapper = mount(ProgressBar, { props: { value: -20 } })
    const bar = wrapper.find('[role="progressbar"] > div')
    expect(bar.attributes('style')).toContain('width: 0%')
  })
})

describe('StatCard', () => {
  it('pokazuje wartość i deltę', () => {
    const wrapper = mount(StatCard, { props: { label: 'Zadania', value: 4, delta: '2 po terminie' } })
    expect(wrapper.text()).toContain('Zadania')
    expect(wrapper.text()).toContain('4')
    expect(wrapper.text()).toContain('2 po terminie')
  })
})
