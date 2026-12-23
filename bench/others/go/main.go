// Four Go encoders behind bwebp's interface: effort is 100 x which one, plus its own level.
package main

import "C"

import (
	"bytes"
	"image"
	"time"
	"unsafe"

	"github.com/HugoSmits86/nativewebp"
	pure "github.com/SeriousBug/webp-go-pure"
	akazwz "github.com/akazwz/webp"
	"github.com/kolesa-team/go-webp/v2/encoder"
	kolesa "github.com/kolesa-team/go-webp/v2/webp"
)

func made(px []byte, w, h, which, level int) []byte {
	var out bytes.Buffer
	picture := &image.NRGBA{Pix: px, Stride: w * 4, Rect: image.Rect(0, 0, w, h)}
	var err error
	switch which {
	case 5:
		err = nativewebp.Encode(&out, picture, &nativewebp.Options{CompressionLevel: nativewebp.CompressionLevel(level)})
	case 6:
		var how *encoder.Options
		if how, err = encoder.NewLosslessEncoderOptions(encoder.PresetDefault, level); err == nil {
			how.Exact = 1
			err = kolesa.Encode(&out, picture, how)
		}
	case 7: // 0 default, 1 fastest, 2 smallest
		err = akazwz.Encode(&out, picture, &akazwz.Options{Lossless: true, Compression: akazwz.CompressionLevel(-level)})
	case 8:
		made, err := pure.EncodeLossless(&pure.Image{Width: w, Height: h, RGBA: px}, &pure.LosslessOptions{Effort: uint8(level)})
		if err != nil {
			return nil
		}
		return made
	}
	if err != nil {
		return nil
	}
	return out.Bytes()
}

func lossy(px []byte, w, h, quality, which, level int) []byte {
	var out bytes.Buffer
	picture := &image.NRGBA{Pix: px, Stride: w * 4, Rect: image.Rect(0, 0, w, h)}
	switch which {
	case 6:
		how, err := encoder.NewLossyEncoderOptions(encoder.PresetDefault, float32(quality))
		if err != nil {
			return nil
		}
		how.Method = level
		if kolesa.Encode(&out, picture, how) != nil {
			return nil
		}
	case 7:
		if akazwz.Encode(&out, picture, &akazwz.Options{Quality: quality, Compression: akazwz.CompressionLevel(-level)}) != nil {
			return nil
		}
	case 8:
		how := pure.LossyOptions{Quality: uint8(quality), Effort: uint8(level)}
		if made, err := pure.EncodeLossy(&pure.Image{Width: w, Height: h, RGBA: px}, &how); err == nil {
			return made
		}
	}
	return out.Bytes()
}

//export bwebp_file
func bwebp_file(data unsafe.Pointer, room uint64, w, h, quality, effort, exact uint32) uint32 {
	all := unsafe.Slice((*byte)(data), room)
	var out []byte
	if px := all[: w*h*4 : w*h*4]; quality > 100 {
		out = made(px, int(w), int(h), int(effort/100), int(effort%100))
	} else {
		out = lossy(px, int(w), int(h), int(quality), int(effort/100), int(effort%100))
	}
	if len(out) > len(all) {
		return 0
	}
	return uint32(copy(all, out))
}

// An animation. The file replaces the frames in data.
//
//export bwebp_film
func bwebp_film(data unsafe.Pointer, room uint64, w, h, count, ms, quality, effort uint32) uint32 {
	all := unsafe.Slice((*byte)(data), room)
	size := int(w * h * 4)
	var out bytes.Buffer
	var frames []image.Image
	for i := range int(count) {
		frames = append(frames, &image.NRGBA{Pix: all[i*size : (i+1)*size : (i+1)*size], Stride: int(w) * 4, Rect: image.Rect(0, 0, int(w), int(h))})
	}
	var err error
	switch level := int(effort % 100); effort / 100 {
	case 5:
		if quality <= 100 {
			return 0
		}
		film := &nativewebp.Animation{Images: frames, Durations: make([]uint, count), Disposals: make([]uint, count)}
		for i := range film.Durations {
			film.Durations[i] = uint(ms)
		}
		err = nativewebp.EncodeAll(&out, film, &nativewebp.Options{CompressionLevel: nativewebp.CompressionLevel(level)})
	case 7:
		film := &akazwz.Animation{Images: frames}
		for range frames {
			film.Delay = append(film.Delay, time.Duration(ms)*time.Millisecond)
		}
		err = akazwz.EncodeAll(&out, film, &akazwz.Options{Lossless: quality > 100, Quality: int(min(quality, 100)), Compression: akazwz.CompressionLevel(-level)})
	default:
		return 0
	}
	if err != nil || out.Len() > len(all) {
		return 0
	}
	return uint32(copy(all, out.Bytes()))
}

func main() {}
