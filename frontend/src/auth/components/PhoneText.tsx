type Props = {
  value: string
  className?: string
}

/** Always render phone numbers LTR so RTL layout does not reorder digit groups. */
export function PhoneText({ value, className }: Props) {
  return (
    <bdi className={className ? `phone-number ${className}` : 'phone-number'} dir="ltr">
      {value}
    </bdi>
  )
}
