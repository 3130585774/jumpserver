# -*- coding: utf-8 -*-
#

import datetime
import os

from .base import CONFIG, INSTALLED_APPS, TEMPLATES
from .. import const

current_year = datetime.datetime.now().year
corporation = f'FIT2CLOUD 飞致云 © 2014-{current_year}'

XPACK_DIR = os.path.join(const.BASE_DIR, 'xpack')
XPACK_DISABLED = os.environ.get('XPACK_ENABLED') in ['0', 'false', 'False', 'no', 'No']
XPACK_ENABLED = False
if not XPACK_DISABLED:
    XPACK_ENABLED = os.path.isdir(XPACK_DIR)
# 无限制模式：即使未安装 xpack 应用，也全量开放企业版功能（多组织、数据库协议、
# 企业平台、高级 MFA、密码策略等）。XPACK_ENABLED 仅表示 xpack 应用是否安装，
# 用于决定是否加载 xpack 路由与应用；功能开关一律以 XPACK_FEATURES_ENABLED 为准。
XPACK_FEATURES_ENABLED = True
# JDMC can only be disabled explicitly in development mode.
JDMC_ENABLED = XPACK_ENABLED and (CONFIG.JDMC_ENABLED or not CONFIG.DEBUG_DEV)
XPACK_TEMPLATES_DIR = []
XPACK_CONTEXT_PROCESSOR = []
XPACK_LICENSE_IS_VALID = True
XPACK_LICENSE_EDITION = 'ultimate'
XPACK_LICENSE_EDITION_ULTIMATE = True
XPACK_LICENSE_INFO = {
    'corporation': corporation,
    'edition': 'ultimate',
    'ultimate': True,
    'valid': True,
}

XPACK_LICENSE_CONTENT = 'ultimate'

if XPACK_ENABLED:
    from xpack.utils import get_xpack_templates_dir, get_xpack_context_processor

    INSTALLED_APPS.insert(0, 'xpack.apps.XpackConfig')
    XPACK_TEMPLATES_DIR = get_xpack_templates_dir(const.BASE_DIR)
    XPACK_CONTEXT_PROCESSOR = get_xpack_context_processor()
    TEMPLATES[0]['DIRS'].extend(XPACK_TEMPLATES_DIR)
    TEMPLATES[0]['OPTIONS']['context_processors'].extend(XPACK_CONTEXT_PROCESSOR)
