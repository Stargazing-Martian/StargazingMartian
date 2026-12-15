// These are published mosaics, not a claimed 360x180 spherical camera image.
// Unknown elevation coverage / horizon is never inferred from aspect ratio.
export function panoramaTileSource(photo, pageUrl) {
    if (photo.viewer !== 'tiled-mosaic' || photo.haov !== 360 ||
        !Number.isInteger(photo.width) || !Number.isInteger(photo.height) ||
        !Array.isArray(photo.levels) || !photo.levels.length) throw new Error('Unsupported panorama metadata');
    const levels = photo.levels;
    const native = levels.at(-1);
    if (native.width !== photo.width || native.height !== photo.height || native.extension !== 'webp') {
        throw new Error('Native-resolution panorama tiles are missing');
    }
    const root = new URL(`${photo.tileRoot}/`, pageUrl).href;
    return {
        width: photo.width, height: photo.height,
        tileSize: photo.tileSize, tileOverlap: 0, minLevel: 0, maxLevel: levels.length - 1,
        getLevelScale(level) { return levels[level].width / photo.width; },
        getTileUrl(level, x, y) {
            const item = levels[level];
            return `${root}${item.level}/${x}-${y}.${item.extension}`;
        },
    };
}
