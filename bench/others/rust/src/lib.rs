//! Four Rust encoders behind bwebp's interface: effort is 100 x which one, plus its own level.
use std::slice;

fn made(px: &[u8], w: u32, h: u32, which: u32, level: u8) -> Option<Vec<u8>> {
    match which {
        1 => {
            let mut out = Vec::new();
            image_webp::WebPEncoder::new(&mut out).encode(px, w, h, image_webp::ColorType::Rgba8).ok()?;
            Some(out)
        }
        2 => {
            let how = zenwebp::LosslessConfig::new().with_method(level).with_exact(true);
            zenwebp::EncodeRequest::lossless(&how, px, zenwebp::PixelLayout::Rgba8, w, h).encode().ok()
        }
        3 => {
            let picture = webp_rust::ImageBuffer { width: w as usize, height: h as usize, rgba: px.to_vec() };
            webp_rust::encode_lossless_with_config(&picture, &webp_rust::LosslessEncodingConfig { z_level: level }, None).ok()
        }
        4 => oxideav_webp::encode_rgba8(w, h, px, &oxideav_webp::EncodeOptions::default().with_method(level)).ok(),
        _ => None,
    }
}

/// # Safety
/// `data` must hold `room` bytes that start with `w * h` RGBA pixels.
#[no_mangle]
pub unsafe extern "C" fn bwebp_file(data: *mut u8, room: u64, w: u32, h: u32, quality: u32, effort: u32, _exact: u32) -> u32 {
    let data = slice::from_raw_parts_mut(data, room as usize);
    let (px, which, level) = (&data[..w as usize * h as usize * 4], effort / 100, (effort % 100) as u8);
    match if quality > 100 { made(px, w, h, which, level) } else { lossy(px, w, h, quality, which, level) } {
        Some(out) if out.len() <= data.len() => { data[..out.len()].copy_from_slice(&out); out.len() as u32 }
        _ => 0,
    }
}

/// A lossy file.
fn lossy(px: &[u8], w: u32, h: u32, quality: u32, which: u32, level: u8) -> Option<Vec<u8>> {
    match which {
        1 => {
            let mut out = Vec::new();
            let mut encoder = image_webp::WebPEncoder::new(&mut out);
            let mut how = image_webp::EncoderParams::default();
            how.use_lossy = true;
            how.lossy_quality = quality as u8;
            encoder.set_params(how);
            encoder.encode(px, w, h, image_webp::ColorType::Rgba8).ok()?;
            Some(out)
        }
        2 => {
            let how = zenwebp::LossyConfig::new().with_quality(quality as f32).with_method(level);
            zenwebp::EncodeRequest::lossy(&how, px, zenwebp::PixelLayout::Rgba8, w, h).encode().ok()
        }
        3 => {
            let picture = webp_rust::ImageBuffer { width: w as usize, height: h as usize, rgba: px.to_vec() };
            let how = webp_rust::LossyEncodingConfig { quality: quality as f32, method: level, ..Default::default() };
            webp_rust::encode_lossy_with_config(&picture, &how, None).ok()
        }
        4 => oxideav_webp::encode_rgba8(w, h, px, &oxideav_webp::EncodeOptions::default().with_method(level).with_quality(quality as f32)).ok(),
        _ => None,
    }
}

fn film(px: &[u8], w: u32, h: u32, ms: u32, quality: u32, which: u32, level: u8) -> Option<Vec<u8>> {
    let frames = px.chunks_exact(w as usize * h as usize * 4);
    match which {
        2 => {
            let how = if quality > 100 { zenwebp::EncoderConfig::Lossless(zenwebp::LosslessConfig::new().with_method(level).with_exact(true)) }
                else { zenwebp::EncoderConfig::Lossy(zenwebp::LossyConfig::new().with_quality(quality as f32).with_method(level)) };
            let mut film = zenwebp::mux::AnimationEncoder::new(w, h, Default::default()).ok()?;
            for (i, frame) in frames.enumerate() { film.add_frame(frame, zenwebp::PixelLayout::Rgba8, i as u32 * ms, &how).ok()?; }
            film.finalize(ms).ok()
        }
        4 => {
            let shown = Some(std::time::Duration::from_millis(ms as u64));
            let frames: Option<Vec<_>> = frames.map(|f| {
                let plane = oxideav_webp::Plane::packed(w as usize * 4, f.to_vec());
                Some(oxideav_webp::Frame::new(oxideav_webp::WebpImage::new(w, h, oxideav_webp::WebpPixelFormat::Rgba, vec![plane]).ok()?, shown))
            }).collect();
            let how = oxideav_webp::EncodeOptions::default().with_method(level);
            oxideav_webp::encode_all(&frames?, &if quality > 100 { how } else { how.with_quality(quality as f32) }).ok()
        }
        _ => None,
    }
}

/// An animation. The file replaces the frames in `data`.
///
/// # Safety
/// `data` must hold `room` bytes that start with `count` frames of `w * h` RGBA pixels.
#[no_mangle]
pub unsafe extern "C" fn bwebp_film(data: *mut u8, room: u64, w: u32, h: u32, count: u32, ms: u32, quality: u32, effort: u32) -> u32 {
    let data = slice::from_raw_parts_mut(data, room as usize);
    match film(&data[..w as usize * h as usize * 4 * count as usize], w, h, ms, quality, effort / 100, (effort % 100) as u8) {
        Some(out) if out.len() <= data.len() => { data[..out.len()].copy_from_slice(&out); out.len() as u32 }
        _ => 0,
    }
}
