"""GameAssetHub: look at and review a project's models, pictures and sounds. It also keeps the questions AI agents ask in words."""
from plugins import Plugin

PLUGIN = Plugin(
    id='asset-hub',
    name={'ko': '에셋 허브', 'en': 'Asset hub', 'ja': 'アセットハブ', 'zh': '资源中心'},
    about={'ko': '모델, 그림, 소리를 보고 고르는 곳', 'en': 'Look at and choose models, pictures and sounds', 'ja': 'モデル、画像、音を見て選ぶ場所', 'zh': '查看和挑选模型、图片、声音的地方'},
    icon='M12 3a9 9 0 1 0 0 18c2 0 2.200-1.400 1.500-2.500s0-2.500 1.500-2.500h2a4 4 0 0 0 4-4c0-5-4-9-9-9ZM7.500 12v.1M9.500 8v.1M14.500 8v.1M17 11.500v.1',
    repository='https://github.com/SoftHamzzi/GameAssetHub.git',
    oldest='1.6.0',
    ports=range(8765, 8773),
    page='/assethub/',
    settings_file='hub_config.json',
    inbox=True,
    questions='questions',
    kit_folder='GameAssetHub',
    keeps='.assethub',
    old_key='asset_hub',
)
