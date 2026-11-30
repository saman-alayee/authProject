import { toDisplayPhone } from '../../validators/phone'
import { PhoneText } from '../PhoneText'
import { PencilIcon } from './PencilIcon'

type Props = {
  phone: string
  onEdit: () => void
}

export function PhoneRow({ phone, onEdit }: Props) {
  return (
    <div className="phone-row">
      <PhoneText value={toDisplayPhone(phone)} className="phone-row-number" />
      <button type="button" className="link-btn edit-link" onClick={onEdit}>
        <PencilIcon />
        ویرایش شماره
      </button>
    </div>
  )
}
