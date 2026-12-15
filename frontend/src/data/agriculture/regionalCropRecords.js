export const REGIONAL_CROP_RECORDS = []

function hasRequiredAttribution(source) {
  return Boolean(
    source?.organization
    && source?.title
    && source?.url
    && source?.applicableRegion
    && Object.prototype.hasOwnProperty.call(source, 'publicationDate')
  )
}

export function getRegionalCropRecords({ stateCode, crop }) {
  if (!stateCode || !crop) return []

  return REGIONAL_CROP_RECORDS.filter((record) => (
    record.stateCode === stateCode
    && record.crop === crop
    && hasRequiredAttribution(record.source)
  ))
}
