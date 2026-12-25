# HD tests of the original pickup

[Frame 461 · The customer looks up at 15.33 seconds](frame-461.jpg)

[![Frame 461 from the eagle's camera](frame-461.jpg)](frame-461.jpg)

[Frame 481 · Talon contact at 16 seconds](frame-481.jpg)

Blender 4.3.2 rendered these stills at 1920 × 1080 with the [HD settings](../run.py) from [the scene used for the motion test](https://github.com/nullrime/eagle-nyc/tree/2c5f1d27202c8453dc5e77d544b7953a50ac9b07). Cycles used adaptive sampling up to 96 samples per pixel, eight light bounces and a shutter of 0.385 frames. This Linux build lacked integrated denoising. The images were denoised in linear light with Open Image Denoise using the albedo and normal passes, then exported with Blender's AgX view transform as full-size JPEGs.

## Shutter test

During the exposure for frame 461, a point on the tip of the nose moves 11.0 pixels in the projected image. Reducing the shutter from 0.385 to 0.09 frames brings that displacement to 2.6 pixels. Both crops show the same 512 × 400 area at native HD resolution. The right side is a separate Cycles render with a shorter exposure. The production settings are unchanged.

[![Customer with the original and shorter shutter at frame 461](shutter-461.jpg)](shutter-461.jpg)

At frame 481 the projected center of the meal moves 28.8 pixels over the original shutter interval and 7.6 pixels with the shorter shutter. Both measurements use the camera and animated object transforms at the beginning and end of the exposure.

[![Hot dog with the original and shorter shutter at frame 481](shutter-481.jpg)](shutter-481.jpg)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and [NYC Open Data](https://data.cityofnewyork.us/d/5zhs-2jue). The customer uses [Sig Piccolo Low Def](https://sketchfab.com/3d-models/sig-piccolo-low-def-0e27fc9592af46f6b82d2ce7255ef1d8) by [De Artis Digitale](https://sketchfab.com/ironivan), adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Source details and modifications](../DATA.md#customer-scan).
