set -eu
# Compile the original panels and the approved clean scene to native RGB texture tiles.
convert "$1" -crop 831x454+1+1 +repage -resize 1024x512\! -crop 512x512 +repage -sampling-factor 4:4:4 -quality 97 -interlace none "$3/KZA%d.JPG"
convert "$1" -crop 831x454+840+1 +repage -resize 1024x512\! -crop 512x512 +repage -sampling-factor 4:4:4 -quality 97 -interlace none "$3/KZB%d.JPG"
convert "$2" -resize 2048x1024\! -crop 512x512 +repage -sampling-factor 4:4:4 -quality 97 -interlace none "$3/KZM%d.JPG"
convert "$4" -resize 2048x1024\! -crop 512x512 +repage -sampling-factor 4:4:4 -quality 94 -interlace none "$3/KZD%d.JPG"
