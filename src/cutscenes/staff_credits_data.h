#ifndef CUTSCENES_STAFF_CREDITS_DATA_H
#define CUTSCENES_STAFF_CREDITS_DATA_H

/* The staff credits' data (event_blob_b: StaffCreditsLoop loads it to gEventBlob), built from typed sources
 * in assets/cutscenes/staff_credits/: paths.records.inc.c (the camera paths), the images and palettes (PNG), and
 * lists.records.inc.c (the image lists and gSceneSequence, cutscenes/staff_credits.h). An image's stored width is its
 * width rounded up to 16 pixels (DrawCreditImages loads rows of (width + 15) & ~15); a list ends with a zero
 * record, so an image added to a scene goes before it. */

#include "common.h"
#include "cutscenes/staff_credits.h"

extern ModelKeyFrame gCreditScene12PathKeys[];   /* scene 12 on map 0, its camera path's keys */
extern CameraPath gCreditScene12Path[];   /* scene 12 on map 0, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene0PathKeys[];   /* scene 0 on map 0, its camera path's keys */
extern CameraPath gCreditScene0Path[];   /* scene 0 on map 0, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene11PathKeys[];   /* scene 11 on map 1, its camera path's keys */
extern CameraPath gCreditScene11Path[];   /* scene 11 on map 1, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene10PathKeys[];   /* scene 10 on map 3, its camera path's keys */
extern CameraPath gCreditScene10Path[];   /* scene 10 on map 3, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene9PathKeys[];   /* scene 9 on map 4, its camera path's keys */
extern CameraPath gCreditScene9Path[];   /* scene 9 on map 4, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene8PathKeys[];   /* scene 8 on map 6, its camera path's keys */
extern CameraPath gCreditScene8Path[];   /* scene 8 on map 6, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene7PathKeys[];   /* scene 7 on map 8, its camera path's keys */
extern CameraPath gCreditScene7Path[];   /* scene 7 on map 8, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene6PathKeys[];   /* scene 6 on map 9, its camera path's keys */
extern CameraPath gCreditScene6Path[];   /* scene 6 on map 9, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene5PathKeys[];   /* scene 5 on map 10, its camera path's keys */
extern CameraPath gCreditScene5Path[];   /* scene 5 on map 10, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene3PathKeys[];   /* scene 3 on map 11, its camera path's keys */
extern CameraPath gCreditScene3Path[];   /* scene 3 on map 11, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene2PathKeys[];   /* scene 2 on map 11, its camera path's keys */
extern CameraPath gCreditScene2Path[];   /* scene 2 on map 11, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene1PathKeys[];   /* scene 1 on map 11, its camera path's keys */
extern CameraPath gCreditScene1Path[];   /* scene 1 on map 11, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene4PathKeys[];   /* scene 4 on map 12, its camera path's keys */
extern CameraPath gCreditScene4Path[];   /* scene 4 on map 12, its camera path, 600 frames */
extern ModelKeyFrame gCreditScene13PathKeys[];   /* scene 13 on map 13, its camera path's keys */
extern CameraPath gCreditScene13Path[];   /* scene 13 on map 13, its camera path, 1500 frames */
extern u16 gCreditScene13Image0Palette[];   /* scene 13, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene13Image0[];   /* scene 13, image 0, 80 x 33, stored 80 wide, CI4 */
extern u8 gCreditScene0Image0[];   /* scene 0, image 0, 144 x 12, stored 144 wide, CI4 */
extern u16 gCreditScene0Image0Palette[];   /* scene 0, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene0Image1[];   /* scene 0, image 1, 188 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene0Image1Palette[];   /* scene 0, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene0Image2[];   /* scene 0, image 2, 84 x 12, stored 96 wide, CI4 */
extern u16 gCreditScene0Image2Palette[];   /* scene 0, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene0Image3[];   /* scene 0, image 3, 124 x 14, stored 128 wide, CI4 */
extern u16 gCreditScene0Image3Palette[];   /* scene 0, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image0[];   /* scene 1, image 0, 127 x 12, stored 128 wide, CI4 */
extern u16 gCreditScene1Image0Palette[];   /* scene 1, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image1[];   /* scene 1, image 1, 68 x 17, stored 80 wide, CI4 */
extern u16 gCreditScene1Image1Palette[];   /* scene 1, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image2[];   /* scene 1, image 2, 142 x 14, stored 144 wide, CI4 */
extern u16 gCreditScene1Image2Palette[];   /* scene 1, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image3[];   /* scene 1, image 3, 107 x 14, stored 112 wide, CI4 */
extern u16 gCreditScene1Image3Palette[];   /* scene 1, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image4[];   /* scene 1, image 4, 69 x 12, stored 80 wide, CI4 */
extern u16 gCreditScene1Image4Palette[];   /* scene 1, image 4's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image5[];   /* scene 1, image 5, 149 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene1Image5Palette[];   /* scene 1, image 5's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene1Image6[];   /* scene 1, image 6, 191 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene1Image6Palette[];   /* scene 1, image 6's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image0[];   /* scene 2, image 0, 80 x 12, stored 80 wide, CI4 */
extern u16 gCreditScene2Image0Palette[];   /* scene 2, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image1[];   /* scene 2, image 1, 166 x 14, stored 176 wide, CI4 */
extern u16 gCreditScene2Image1Palette[];   /* scene 2, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image2[];   /* scene 2, image 2, 193 x 14, stored 208 wide, CI4 */
extern u16 gCreditScene2Image2Palette[];   /* scene 2, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image3[];   /* scene 2, image 3, 195 x 14, stored 208 wide, CI4 */
extern u16 gCreditScene2Image3Palette[];   /* scene 2, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image4[];   /* scene 2, image 4, 185 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene2Image4Palette[];   /* scene 2, image 4's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image5[];   /* scene 2, image 5, 162 x 14, stored 176 wide, CI4 */
extern u16 gCreditScene2Image5Palette[];   /* scene 2, image 5's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image6[];   /* scene 2, image 6, 135 x 12, stored 144 wide, CI4 */
extern u16 gCreditScene2Image6Palette[];   /* scene 2, image 6's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene2Image7[];   /* scene 2, image 7, 157 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene2Image7Palette[];   /* scene 2, image 7's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene3Image0[];   /* scene 3, image 0, 66 x 12, stored 80 wide, CI4 */
extern u16 gCreditScene3Image0Palette[];   /* scene 3, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene3Image1[];   /* scene 3, image 1, 144 x 14, stored 144 wide, CI4 */
extern u16 gCreditScene3Image1Palette[];   /* scene 3, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene3Image2[];   /* scene 3, image 2, 149 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene3Image2Palette[];   /* scene 3, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene3Image3[];   /* scene 3, image 3, 155 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene3Image3Palette[];   /* scene 3, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene4Image0[];   /* scene 4, image 0, 107 x 12, stored 112 wide, CI4 */
extern u16 gCreditScene4Image0Palette[];   /* scene 4, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene4Image1[];   /* scene 4, image 1, 112 x 14, stored 112 wide, CI4 */
extern u16 gCreditScene4Image1Palette[];   /* scene 4, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene4Image2[];   /* scene 4, image 2, 154 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene4Image2Palette[];   /* scene 4, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene4Image3[];   /* scene 4, image 3, 184 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene4Image3Palette[];   /* scene 4, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image0[];   /* scene 5, image 0, 85 x 12, stored 96 wide, CI4 */
extern u16 gCreditScene5Image0Palette[];   /* scene 5, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image1[];   /* scene 5, image 1, 125 x 14, stored 128 wide, CI4 */
extern u16 gCreditScene5Image1Palette[];   /* scene 5, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image2[];   /* scene 5, image 2, 186 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene5Image2Palette[];   /* scene 5, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image3[];   /* scene 5, image 3, 159 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene5Image3Palette[];   /* scene 5, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image4[];   /* scene 5, image 4, 137 x 14, stored 144 wide, CI4 */
extern u16 gCreditScene5Image4Palette[];   /* scene 5, image 4's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image5[];   /* scene 5, image 5, 127 x 14, stored 128 wide, CI4 */
extern u16 gCreditScene5Image5Palette[];   /* scene 5, image 5's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene5Image6[];   /* scene 5, image 6, 139 x 14, stored 144 wide, CI4 */
extern u16 gCreditScene5Image6Palette[];   /* scene 5, image 6's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene6Image0[];   /* scene 6, image 0, 129 x 12, stored 144 wide, CI4 */
extern u16 gCreditScene6Image0Palette[];   /* scene 6, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene6Image1[];   /* scene 6, image 1, 191 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene6Image1Palette[];   /* scene 6, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene7Image0[];   /* scene 7, image 0, 168 x 12, stored 176 wide, CI4 */
extern u16 gCreditScene7Image0Palette[];   /* scene 7, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene7Image1[];   /* scene 7, image 1, 197 x 14, stored 208 wide, CI4 */
extern u16 gCreditScene7Image1Palette[];   /* scene 7, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene7Image2[];   /* scene 7, image 2, 183 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene7Image2Palette[];   /* scene 7, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene7Image3[];   /* scene 7, image 3, 138 x 12, stored 144 wide, CI4 */
extern u16 gCreditScene7Image3Palette[];   /* scene 7, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene7Image4[];   /* scene 7, image 4, 157 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene7Image4Palette[];   /* scene 7, image 4's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image0[];   /* scene 8, image 0, 140 x 10, stored 144 wide, CI4 */
extern u16 gCreditScene8Image0Palette[];   /* scene 8, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image1[];   /* scene 8, image 1, 167 x 14, stored 176 wide, CI4 */
extern u16 gCreditScene8Image1Palette[];   /* scene 8, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image2[];   /* scene 8, image 2, 157 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene8Image2Palette[];   /* scene 8, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image3[];   /* scene 8, image 3, 109 x 14, stored 112 wide, CI4 */
extern u16 gCreditScene8Image3Palette[];   /* scene 8, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image4[];   /* scene 8, image 4, 148 x 12, stored 160 wide, CI4 */
extern u16 gCreditScene8Image4Palette[];   /* scene 8, image 4's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene8Image5[];   /* scene 8, image 5, 173 x 14, stored 176 wide, CI4 */
extern u16 gCreditScene8Image5Palette[];   /* scene 8, image 5's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene9Image0[];   /* scene 9, image 0, 200 x 12, stored 208 wide, CI4 */
extern u16 gCreditScene9Image0Palette[];   /* scene 9, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene9Image1[];   /* scene 9, image 1, 147 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene9Image1Palette[];   /* scene 9, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene9Image2[];   /* scene 9, image 2, 68 x 12, stored 80 wide, CI4 */
extern u16 gCreditScene9Image2Palette[];   /* scene 9, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene9Image3[];   /* scene 9, image 3, 159 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene9Image3Palette[];   /* scene 9, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene10Image0[];   /* scene 10, image 0, 130 x 12, stored 144 wide, CI4 */
extern u16 gCreditScene10Image0Palette[];   /* scene 10, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene10Image1[];   /* scene 10, image 1, 145 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene10Image1Palette[];   /* scene 10, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene10Image2[];   /* scene 10, image 2, 113 x 12, stored 128 wide, CI4 */
extern u16 gCreditScene10Image2Palette[];   /* scene 10, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene10Image3[];   /* scene 10, image 3, 160 x 14, stored 160 wide, CI4 */
extern u16 gCreditScene10Image3Palette[];   /* scene 10, image 3's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene11Image0[];   /* scene 11, image 0, 121 x 12, stored 128 wide, CI4 */
extern u16 gCreditScene11Image0Palette[];   /* scene 11, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene11Image1[];   /* scene 11, image 1, 169 x 14, stored 176 wide, CI4 */
extern u16 gCreditScene11Image1Palette[];   /* scene 11, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene11Image2[];   /* scene 11, image 2, 245 x 14, stored 256 wide, CI4 */
extern u16 gCreditScene11Image2Palette[];   /* scene 11, image 2's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene12Image0[];   /* scene 12, image 0, 66 x 12, stored 80 wide, CI4 */
extern u16 gCreditScene12Image0Palette[];   /* scene 12, image 0's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern u8 gCreditScene12Image1[];   /* scene 12, image 1, 177 x 14, stored 192 wide, CI4 */
extern u16 gCreditScene12Image1Palette[];   /* scene 12, image 1's 16 colours, which gDPLoadTLUT_pal16 loads; DrawCreditImages clears colour 0 when the image starts */
extern CreditImage gCreditScene0Images[];   /* scene 0's credit images, 4, then a zero record that ends the list */
extern CreditImage gCreditScene1Images[];   /* scene 1's credit images, 7, then a zero record that ends the list */
extern CreditImage gCreditScene2Images[];   /* scene 2's credit images, 8, then a zero record that ends the list */
extern CreditImage gCreditScene3Images[];   /* scene 3's credit images, 4, then a zero record that ends the list */
extern CreditImage gCreditScene4Images[];   /* scene 4's credit images, 4, then a zero record that ends the list */
extern CreditImage gCreditScene5Images[];   /* scene 5's credit images, 7, then a zero record that ends the list */
extern CreditImage gCreditScene6Images[];   /* scene 6's credit images, 2, then a zero record that ends the list */
extern CreditImage gCreditScene7Images[];   /* scene 7's credit images, 5, then a zero record that ends the list */
extern CreditImage gCreditScene8Images[];   /* scene 8's credit images, 7, then a zero record that ends the list */
extern CreditImage gCreditScene9Images[];   /* scene 9's credit images, 4, then a zero record that ends the list */
extern CreditImage gCreditScene10Images[];   /* scene 10's credit images, 4, then a zero record that ends the list */
extern CreditImage gCreditScene11Images[];   /* scene 11's credit images, 3, then a zero record that ends the list */
extern CreditImage gCreditScene12Images[];   /* scene 12's credit images, 2, then a zero record that ends the list */
extern CreditImage gCreditScene13Images[];   /* scene 13's credit images, 1, then a zero record that ends the list */

#endif
