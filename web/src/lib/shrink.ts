/* Shrink a camera photo in the browser before it is uploaded.
 *
 * Two reasons, and the second one matters more:
 *
 * 1. A phone camera writes 4-12 MB per photo, and the server will not take
 *    anything over 4 MB. Refusing the farmer's photo for being too good is a
 *    silly way to fail.
 * 2. This app is for someone standing in a field on a weak connection.
 *    Uploading 9 MB there can take a minute and may not finish at all;
 *    400 kB usually will.
 *
 * The server looks at a 224px crop, so 1600px on the long side is already far
 * more detail than the model or Gemini can use. Nothing diagnostic is lost.
 */

const LONG_SIDE = 1600
const QUALITY = 0.85

export async function shrink(file: File): Promise<File> {
  // A small file, or a format a canvas may not decode: send it untouched.
  if (file.size < 600 * 1024 || !/^image\/(jpeg|png|webp)$/.test(file.type)) return file

  let bitmap: ImageBitmap
  try {
    // imageOrientation honours the EXIF rotation tag, so a photo taken
    // sideways does not reach the model upside down.
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    return file // an old browser, or a file the decoder refused
  }

  const scale = Math.min(1, LONG_SIDE / Math.max(bitmap.width, bitmap.height))
  const w = Math.round(bitmap.width * scale)
  const h = Math.round(bitmap.height * scale)

  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  if (!ctx) {
    bitmap.close()
    return file
  }
  ctx.drawImage(bitmap, 0, 0, w, h)
  bitmap.close()

  const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', QUALITY))
  canvas.width = canvas.height = 0 // let a low-memory phone reclaim it now
  if (!blob || blob.size >= file.size) return file

  // Re-encoding also drops the EXIF block, so the GPS tag and the camera
  // details the phone wrote into the photo never leave the handset.
  return new File([blob], 'leaf.jpg', { type: 'image/jpeg', lastModified: Date.now() })
}
