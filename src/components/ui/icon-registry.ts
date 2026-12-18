import { h } from 'vue'
import type { FunctionalComponent } from 'vue'

type IconProps = { size?: number; stroke?: number }

const svg = (paths: string[]): FunctionalComponent<IconProps> => {
  const Icon: FunctionalComponent<IconProps> = (props) =>
    h(
      'svg',
      {
        xmlns: 'http://www.w3.org/2000/svg',
        viewBox: '0 0 24 24',
        width: props.size ?? 16,
        height: props.size ?? 16,
        fill: 'none',
        stroke: 'currentColor',
        'stroke-width': props.stroke ?? 1.5,
        'stroke-linecap': 'round',
        'stroke-linejoin': 'round',
        'aria-hidden': 'true',
      },
      paths.map((d) => h('path', { d })),
    )
  Icon.props = { size: { type: Number }, stroke: { type: Number } }
  return Icon
}

export const LayoutDashboard = svg([
  'M3 3h7v7H3z',
  'M14 3h7v4h-7z',
  'M14 10h7v11h-7z',
  'M3 13h7v8H3z',
])
export const Notebook = svg(['M5 4h11l3 3v13H5z', 'M9 9h6', 'M9 13h6', 'M9 17h4'])
export const FileText = svg(['M6 3h8l4 4v14H6z', 'M14 3v4h4', 'M9 12h6', 'M9 16h6'])
export const Bot = svg(['M12 3v3', 'M5 8h14v11H5z', 'M9 13h.01', 'M15 13h.01', 'M9 16h6'])
export const Code2 = svg(['M8 6 3 12l5 6', 'M16 6l5 6-5 6', 'M13 5l-2 14'])
export const CheckSquare = svg(['M4 4h16v16H4z', 'M8 12l3 3 5-6'])
export const Building2 = svg([
  'M4 21V6l7-3v18',
  'M11 21h9V10l-9-4',
  'M7 9h.01',
  'M7 13h.01',
  'M15 13h.01',
])
export const BarChart3 = svg(['M4 20V10', 'M10 20V4', 'M16 20v-7', 'M22 20H2'])
export const Wallet = svg(['M3 7h15a3 3 0 0 1 3 3v7H3z', 'M3 7V5h13', 'M17 13h.01'])
export const KeyRound = svg(['M14 7a4 4 0 1 1-3.6 5.7L4 19v-3h3v-3h3l.4-1.6'])
export const Inbox = svg(['M3 13h5l2 3h4l2-3h5', 'M3 13 6 5h12l3 8v6H3z'])
export const Activity = svg(['M3 12h4l3 8 4-16 3 8h4'])
export const Search = svg(['M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z', 'M20 20l-4-4'])
export const Plus = svg(['M12 5v14', 'M5 12h14'])
export const Trash = svg(['M4 7h16', 'M9 7V4h6v3', 'M6 7l1 13h10l1-13'])
export const Pin = svg(['M9 4h6l-1 6 4 3v2H6v-2l4-3z', 'M12 15v5'])
export const Sun = svg([
  'M12 5v2',
  'M12 17v2',
  'M5 12H3',
  'M21 12h-2',
  'M7 7 5.5 5.5',
  'M18.5 18.5 17 17',
  'M7 17l-1.5 1.5',
  'M18.5 5.5 17 7',
  'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
])
export const Moon = svg(['M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z'])
export const Menu = svg(['M4 7h16', 'M4 12h16', 'M4 17h16'])
export const Close = svg(['M6 6l12 12', 'M18 6 6 18'])
export const ArrowRight = svg(['M4 12h16', 'M14 6l6 6-6 6'])
export const Play = svg(['M7 4l13 8-13 8z'])
export const Stop = svg(['M6 6h12v12H6z'])
export const Check = svg(['M4 12l5 5L20 6'])
export const Send = svg(['M4 20 20 4', 'M20 4l-6 16-4-6-6-4z'])
export const Star = svg(['M12 3l2.8 6 6.2.9-4.5 4.4 1 6.2L12 17.8 6.5 20.5l1-6.2L3 9.9 9.2 9z'])
export const Filter = svg(['M3 5h18', 'M7 12h10', 'M10 19h4'])
export const Copy = svg(['M9 9h11v11H9z', 'M5 15V4h11'])
export const ExternalLink = svg(['M14 4h6v6', 'M20 4 10 14', 'M18 14v6H4V6h6'])
export const Clock = svg(['M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16z', 'M12 8v4l3 2'])
export const Refresh = svg(['M20 12a8 8 0 1 1-2.3-5.6', 'M20 4v5h-5'])
export const Command = svg([
  'M9 6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3z',
])
export const Settings = svg([
  'M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  'M4 12h2',
  'M18 12h2',
  'M12 4v2',
  'M12 18v2',
  'M6.3 6.3l1.4 1.4',
  'M16.3 16.3l1.4 1.4',
  'M17.7 6.3l-1.4 1.4',
  'M7.7 16.3l-1.4 1.4',
])
export const Layers = svg(['M12 3 3 8l9 5 9-5z', 'M3 13l9 5 9-5'])
export const PanelLeft = svg(['M4 4h16v16H4z', 'M10 4v16'])
