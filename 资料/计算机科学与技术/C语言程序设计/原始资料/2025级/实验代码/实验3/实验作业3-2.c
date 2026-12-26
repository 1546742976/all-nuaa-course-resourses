#include <stdio.h>

int main()
{
	printf("请依次输入x与y坐标：\n");
	double x,y;
	scanf("%lf%lf",&x,&y);
	if(x==0 || y==0){
		printf("5");
	} else{
		if(x>0){
			if(y>0){
				printf("1");
			}else{
				printf("4");
			}
		}else{
			if(y>0){
				printf("2");
			}else{
				printf("3");
			}
		}
	}
	return 0; 
}
