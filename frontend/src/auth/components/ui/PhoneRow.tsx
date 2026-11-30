import { toDisplayPhone } from '../../validators/phone'
import { PhoneText } from '../PhoneText'
import { PencilIcon } from './PencilIcon'

type Props = {
  phone: string
  onEdit: () => void
  tight?: boolean
  accent?: boolean
}

export function PhoneRow({ phone, onEdit, tight = false, accent = false }: Props) {
  const numberClass = accent ? 'phone-row-number accent' : 'phone-row-number'
  return (
    <div className={`phone-row${tight ? ' tight' : ''}`}>
      <PhoneText value={toDisplayPhone(phone)} className={numberClass} />
      <button type="button" className="link-btn edit-link" onClick={onEdit}>
        <PencilIcon />
        ویرایش شماره
      </button>
    </div>
  )
}
