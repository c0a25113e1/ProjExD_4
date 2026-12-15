import math
import os
import random
import sys
import time
import pygame as pg


WIDTH = 1100  # ゲームウィンドウの幅
HEIGHT = 650  # ゲームウィンドウの高さ
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内or画面外を判定し，真理値タプルを返す関数
    引数：こうかとんや爆弾，ビームなどのRect
    戻り値：横方向，縦方向のはみ出し判定結果（画面内：True／画面外：False）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


def calc_orientation(org: pg.Rect, dst: pg.Rect) -> tuple[float, float]:
    """
    orgから見て，dstがどこにあるかを計算し，方向ベクトルをタプルで返す
    引数1 org：爆弾SurfaceのRect
    引数2 dst：こうかとんSurfaceのRect
    戻り値：orgから見たdstの方向ベクトルを表すタプル
    """
    x_diff, y_diff = dst.centerx-org.centerx, dst.centery-org.centery
    norm = math.sqrt(x_diff**2+y_diff**2)
    return x_diff/norm, y_diff/norm


class Bird(pg.sprite.Sprite):
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -1),
        pg.K_DOWN: (0, +1),
        pg.K_LEFT: (-1, 0),
        pg.K_RIGHT: (+1, 0),
    }

    def __init__(self, num: int, xy: tuple[int, int]):
        """
        こうかとん画像Surfaceを生成する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 xy：こうかとん画像の位置座標タプル
        """
        super().__init__()
        img0 = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        img = pg.transform.flip(img0, True, False)  # デフォルトのこうかとん
        self.imgs = {
            (+1, 0): img,  # 右
            (+1, -1): pg.transform.rotozoom(img, 45, 0.9),  # 右上
            (0, -1): pg.transform.rotozoom(img, 90, 0.9),  # 上
            (-1, -1): pg.transform.rotozoom(img0, -45, 0.9),  # 左上
            (-1, 0): img0,  # 左
            (-1, +1): pg.transform.rotozoom(img0, 45, 0.9),  # 左下
            (0, +1): pg.transform.rotozoom(img, -90, 0.9),  # 下
            (+1, +1): pg.transform.rotozoom(img, -45, 0.9),  # 右下
        }
        self.dire = (+1, 0)
        self.image = self.imgs[self.dire]
        self.rect = self.image.get_rect()
        self.rect.center = xy
        self.speed = 10
        self.state = "normal"
        self.hyper_life = 0

    def change_img(self, num: int, screen: pg.Surface):
        """
        こうかとん画像を切り替え，画面に転送する
        引数1 num：こうかとん画像ファイル名の番号
        引数2 screen：画面Surface
        """
        self.image = pg.transform.rotozoom(pg.image.load(f"fig/{num}.png"), 0, 0.9)
        screen.blit(self.image, self.rect)

    def update(self, key_lst: list[bool], screen: pg.Surface):
        """
        押下キーに応じてこうかとんを移動させる
        引数1 key_lst：押下キーの真理値リスト
        引数2 screen：画面Surface
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        self.rect.move_ip(self.speed*sum_mv[0], self.speed*sum_mv[1])
        if check_bound(self.rect) != (True, True):
            self.rect.move_ip(-self.speed*sum_mv[0], -self.speed*sum_mv[1])
        if not (sum_mv[0] == 0 and sum_mv[1] == 0):
            self.dire = tuple(sum_mv)
            self.image = self.imgs[self.dire]

        # 無敵処理
        if self.state == "hyper":
            self.image = pg.transform.laplacian(self.image)
            self.hyper_life -= 1
            if self.hyper_life < 0:
                self.state = "normal"

        screen.blit(self.image, self.rect)


class Bomb(pg.sprite.Sprite):
    """
    爆弾に関するクラス
    """
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255), (0, 255, 255)]

    def __init__(self, emy: "Enemy", bird: Bird):
        """
        爆弾円Surfaceを生成する
        引数1 emy：爆弾を投下する敵機
        引数2 bird：攻撃対象のこうかとん
        """
        super().__init__()
        rad = random.randint(10, 50)  # 爆弾円の半径：10以上50以下の乱数
        self.image = pg.Surface((2*rad, 2*rad))
        color = random.choice(__class__.colors)  # 爆弾円の色：クラス変数からランダム選択
        pg.draw.circle(self.image, color, (rad, rad), rad)
        self.image.set_colorkey((0, 0, 0))
        self.rect = self.image.get_rect()
        # 爆弾を投下するemyから見た攻撃対象のbirdの方向を計算
        self.vx, self.vy = calc_orientation(emy.rect, bird.rect)  
        self.rect.centerx = emy.rect.centerx
        self.rect.centery = emy.rect.centery+emy.rect.height//2
        self.speed = 6
        self.state = "normal"  # 爆弾の状態（通常/EMP無効化）

    def update(self):
        """
        爆弾を速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        self.rect.move_ip(self.speed*self.vx, self.speed*self.vy)
        if check_bound(self.rect) != (True, True):
            self.kill()


class Beam(pg.sprite.Sprite):
    """
    ビームに関するクラス
    """
    def __init__(self, bird: Bird,angle0=0):
        """
        ビーム画像Surfaceを生成する
        引数 bird：ビームを放つこうかとん
        """
        super().__init__()
        self.vx, self.vy = bird.dire
        angle = math.degrees(math.atan2(-self.vy, self.vx)) + angle0
        self.image = pg.transform.rotozoom(pg.image.load(f"fig/beam.png"), angle, 1.0)
        self.vx = math.cos(math.radians(angle))
        self.vy = -math.sin(math.radians(angle))
        self.rect = self.image.get_rect()
        self.rect.centery = bird.rect.centery+bird.rect.height*self.vy
        self.rect.centerx = bird.rect.centerx+bird.rect.width*self.vx
        self.speed = 10

    def update(self):
        """
        ビームを速度ベクトルself.vx, self.vyに基づき移動させる
        引数 screen：画面Surface
        """
        self.rect.move_ip(self.speed*self.vx, self.speed*self.vy)
        if check_bound(self.rect) != (True, True):
            self.kill()


class Explosion(pg.sprite.Sprite):
    """
    爆発に関するクラス
    """
    def __init__(self, obj: "Bomb|Enemy", life: int):
        """
        爆弾が爆発するエフェクトを生成する
        引数1 obj：爆発するBombまたは敵機インスタンス
        引数2 life：爆発時間
        """
        super().__init__()
        img = pg.image.load(f"fig/explosion.gif")
        self.imgs = [img, pg.transform.flip(img, 1, 1)]
        self.image = self.imgs[0]
        self.rect = self.image.get_rect(center=obj.rect.center)
        self.life = life

    def update(self):
        """
        爆発時間を1減算した爆発経過時間_lifeに応じて爆発画像を切り替えることで
        爆発エフェクトを表現する
        """
        self.life -= 1
        self.image = self.imgs[self.life//10%2]
        if self.life < 0:
            self.kill()


class Enemy(pg.sprite.Sprite):
    """
    敵機に関するクラス
    """
    imgs = [pg.image.load(f"fig/alien{i}.png") for i in range(1, 4)]
    
    def __init__(self):
        super().__init__()
        self.image = pg.transform.rotozoom(random.choice(__class__.imgs), 0, 0.8)
        self.rect = self.image.get_rect()
        self.rect.center = random.randint(0, WIDTH), 0
        self.vx, self.vy = 0, +6
        self.bound = random.randint(50, HEIGHT//2)  # 停止位置
        self.state = "down"  # 降下状態or停止状態
        self.interval = random.randint(50, 300)  # 爆弾投下インターバル

    def update(self):
        """
        敵機を速度ベクトルself.vyに基づき移動（降下）させる
        ランダムに決めた停止位置_boundまで降下したら，_stateを停止状態に変更する
        引数 screen：画面Surface
        """
        if self.rect.centery > self.bound:
            self.vy = 0
            self.state = "stop"
        self.rect.move_ip(self.vx, self.vy)


class Gravity(pg.sprite.Sprite):  # 追加課題２
    """
    重力場に関するクラス
    """
    def __init__(self, life: int):
        """
        重力場のSurfaceを生成する
        引数 life：重力場の発動時間
        """
        super().__init__()

        # 画面全体を覆うSurfaceを生成する
        self.image = pg.Surface((WIDTH, HEIGHT))

        # 黒い矩形を描画し、透明度を設定する
        pg.draw.rect(self.image, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
        self.image.set_alpha(128)
        self.rect = self.image.get_rect()
        self.life = life

    def update(self) -> None:
        """
        重力場の残り時間を減らし、時間切れになったら削除する
        """
        self.life -= 1

        # 残り時間が0未満になったら重力場を削除する
        if self.life < 0:
            self.kill()


class Score:
    """
    打ち落とした爆弾，敵機の数をスコアとして表示するクラス
    爆弾：1点
    敵機：10点
    """
    def __init__(self):
        self.font = pg.font.Font(None, 50)
        self.color = (0, 0, 255)
        self.value = 0
        self.image = self.font.render(f"Score: {self.value}", 0, self.color)
        self.rect = self.image.get_rect()
        self.rect.center = 100, HEIGHT-50

    def update(self, screen: pg.Surface):
        self.image = self.font.render(f"Score: {self.value}", 0, self.color)
        screen.blit(self.image, self.rect)

class Shield(pg.sprite.Sprite):#追加機能5「防御壁」
    def __init__(self,bird:Bird,life:int):
        super().__init__()

        self.image = pg.Surface((20,bird.rect.height*2))
        self.image.set_colorkey((0, 0, 0))
        pg.draw.rect(self.image,(0,0,255),(0,0,20,bird.rect.height*2))
        vx, vy = bird.dire
        angle = math.degrees(math.atan2(-vy, vx))
        self.image = pg.transform.rotozoom(self.image, angle, 1.0)
        self.image.set_colorkey((0, 0, 0))
        self.rect = self.image.get_rect()
        self.rect.centerx = bird.rect.centerx + bird.rect.width * vx
        self.rect.centery = bird.rect.centery + bird.rect.height * vy
        self.life = life


    def update(self):
    
        self.life -= 1
        if self.life < 0:
            self.kill()

class Life():
    """
    残機数を表示するクラス
    初期残機数：3
    爆弾に当たるたびに1減る
    """
    def __init__(self, num: int):
        self.num = num
        self.surface = pg.Surface((40, 40))
        self.surface.set_colorkey((0, 0, 0))
        points = [
            (16*math.sin(t/100)**3 + 20,
            -(13*math.cos(t/100)-5*math.cos(2*t/100)-2*math.cos(3*t/100)-math.cos(4*t/100)) + 20
            ) for t in range(0, 628)
        ]
        pg.draw.polygon(self.surface, (255, 0, 0), points)

    def update(self, screen: pg.Surface):
        for i in range(self.num):
            rct = self.surface.get_rect()
            rct.center = (WIDTH-50 - 50*i, HEIGHT-50)
            screen.blit(self.surface, rct)

class EMP:
    """
    電磁パルスに関するクラス
    """
    def __init__(self, emys: pg.sprite.Group, bombs: pg.sprite.Group):
        """
        電磁パルスを発動する
        引数 emys：敵機のGroup
        引数 bombs：爆弾のGroup
        """
        for emy in emys:  # 敵機を無効化する
            emy.interval = float("inf")  # 爆弾投下できなくする
            emy.image = pg.transform.laplacian(emy.image)  # 見た目を変更
        for bomb in bombs:   # 爆弾を無効化する
            bomb.speed /= 2
            bomb.state = "inactive"
        self.image = pg.Surface((WIDTH, HEIGHT))  # 電磁パルスの見た目
        self.image.fill((255, 255, 0))
        self.image.set_alpha(50)
        self.start = time.time()

    def draw(self, screen: pg.Surface):
        """
        電磁パルスの発動エフェクトを表示する
        """
        if time.time() - self.start < 0.05:
            screen.blit(self.image, (0, 0))

class NeoBeam:
    """
    追加機能６：弾幕
    編集者：C0A25113 佐藤
    Shift+Spaceを押して強めの攻撃を行なうクラス
    """
    def __init__(self, bird: Bird, num: int):
        self.bird = bird
        self.num = num
        self.count = 0
    def gen_beams(self):
        if self.count >= self.num:  #numで受け取った数よりも発射数増えないように
            return None

        # 角度を計算
        angle = 360 / self.num * self.count
        # 360をnumで割ると一発あたりの角度が出て、それにcountかけると次の角度になる

        # Beamを1発生成
        beam = Beam(self.bird, angle)

        # 発射数を1増やす
        self.count += 1

        return beam

def main():
    pg.display.set_caption("真！こうかとん無双")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load(f"fig/pg_bg.jpg")
    score = Score()
    life = Life(3)

    bird = Bird(3, (900, 400))
    bombs = pg.sprite.Group()
    beams = pg.sprite.Group()
    exps = pg.sprite.Group()
    emys = pg.sprite.Group()
    gravities = pg.sprite.Group()  # 追加課題２: 重力場を管理するGroup

    emp = None
    neo = None #追加機能6
    tmr = 0
    clock = pg.time.Clock()
    shields = pg.sprite.Group()#追加機能5「防御壁」：グループクラス
    while True:
        key_lst = pg.key.get_pressed()
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return 0
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_RSHIFT and score.value > 100:
                    bird.state = "hyper"
                    bird.hyper_life = 500
                    score.value -= 100
                if event.key == pg.K_SPACE:  #追加機能6
                    if event.mod & pg.KMOD_LSHIFT:
                        # 左Shift + Space：連続発射を開始
                        neo = NeoBeam(bird, 36)
                    else:
                        # Spaceのみ：通常の弾を発射
                        beams.add(Beam(bird))
                if event.key == pg.K_e:
                    if score.value > 20:
                        score.value -= 20
                        emp = EMP(emys, bombs)
                if event.key == pg.K_s and score.value > 50 and len(shields) == 0:#追加機能5「防御壁」：イベント処理
                    shields.add(Shield(bird, 400))
                    score.value -= 50
                # 追加課題２: Enterキーが押されたとき、スコアが200点より大きければ重力場を発動する
                if event.key == pg.K_RETURN:
                    if score.value >= 200:
                        gravities.add(Gravity(400))
                        score.value -= 200
        # 追加機能6：弾幕の発射
        if neo is not None and tmr % 2 == 0: #存在しているか、2フレームごとか
            beam = neo.gen_beams()
            if beam is None:
                neo = None
            else:
                beams.add(beam)
            

        screen.blit(bg_img, [0, 0])

        if tmr%200 == 0:  # 200フレームに1回，敵機を出現させる
            emys.add(Enemy())

        for emy in emys:
            if emy.state == "stop" and tmr%emy.interval == 0:
                # 敵機が停止状態に入ったら，intervalに応じて爆弾投下
                bombs.add(Bomb(emy, bird))

        for emy in pg.sprite.groupcollide(emys, beams, True, True).keys():  # ビームと衝突した敵機リスト
            exps.add(Explosion(emy, 100))  # 爆発エフェクト
            score.value += 10  # 10点アップ
            bird.change_img(6, screen)  # こうかとん喜びエフェクト

        for bomb in pg.sprite.groupcollide(bombs, beams, True, True).keys():  # ビームと衝突した爆弾リスト
            exps.add(Explosion(bomb, 50))  # 爆発エフェクト
            score.value += 1  # 1点アップ

        # 追加課題２: 重力場に触れた爆弾を撃ち落とし、爆発エフェクトを追加する
        for gravity in gravities:  
            for bomb in pg.sprite.spritecollide(gravity, bombs, True):
                exps.add(Explosion(bomb, 50))

            # 追加課題２: 重力場に触れた敵機を撃ち落とし、爆発エフェクトを追加する
            for emy in pg.sprite.spritecollide(gravity, emys, True):
                exps.add(Explosion(emy, 100))

        for bomb in pg.sprite.spritecollide(bird, bombs, True):  # こうかとんと衝突した爆弾リスト
            if bomb.state == "inactive":  # 爆弾が起爆せず消滅する状態
                continue
            # 無敵処理
            if bird.state == "hyper":
                exps.add(Explosion(bomb, 50))  # 爆発エフェクト
                score.value += 1
            elif life.num < 2:
                bird.change_img(8, screen)  # こうかとん悲しみエフェクト
                score.update(screen)
                pg.display.update()
                time.sleep(2)
                return
            else:
                life.num -= 1  # 残機を1減らす
                exps.add(Explosion(bomb, 50))  # 爆発エフェクト


        for bomb in pg.sprite.groupcollide(bombs, shields, True, False).keys():
            exps.add(Explosion(bomb, 50))   

        shields.update()
        shields.draw(screen)
        bird.update(key_lst, screen)
        beams.update()
        beams.draw(screen)
        emys.update()
        emys.draw(screen)
        bombs.update()
        bombs.draw(screen)
        exps.update()
        exps.draw(screen)
        gravities.update()  # 追加課題２: 重力場の残り時間を更新する
        score.update(screen)
        life.update(screen)

        if emp is not None:
            emp.draw(screen)
            if time.time() - emp.start >= 0.05:
                emp = None
        gravities.draw(screen)  # 追加課題２: 重力場を画面に描画する

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
